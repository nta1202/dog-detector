from django.shortcuts import render
from django.conf import settings
from django.core.files.storage import FileSystemStorage

import os
import json
import pickle
from matplotlib import lines
from matplotlib.style import context
import numpy as np
from PIL import Image

import torch
from transformers import CLIPProcessor, CLIPModel

from rdflib import RDFS
from .KG import g, EX, properties


# ---------------------------------------------------
# 0. INIT
# ---------------------------------------------------
device = "cuda" if torch.cuda.is_available() else "cpu"

MODEL_ID = "openai/clip-vit-base-patch32"
clip_model = CLIPModel.from_pretrained(MODEL_ID).to(device)
clip_processor = CLIPProcessor.from_pretrained(MODEL_ID)

CLASSIFIER_PATH = os.path.join(settings.BASE_DIR, "classifier/models/dog_classifier_model.pkl")
with open(CLASSIFIER_PATH, "rb") as f:
    classifier = pickle.load(f)

CLASS_NAMES = ["Chihuahua", "Dachshund", "Husky"]


# ---------------------------------------------------
# 1. LIST 24 ATTRIBUTES (đồng bộ KG)
# ---------------------------------------------------
ATTRIBUTES = [
    # Chihuahua
    "large erect ears", "apple-shaped head", "short muzzle", "bulging round eyes",
    "tiny fragile body", "very small size", "arched tail", "short smooth coat",
    "slender short legs",

    # Dachshund
    "long elongated body", "very short legs", "droopy long ears",
    "long muzzle", "deep chest", "curved front legs", "smooth short coat",
    "muscular compact torso",

    # Husky
    "wolf-like appearance", "thick double coat", "blue eyes", "heterochromia eyes",
    "athletic body", "bushy curled tail", "pointy erect ears", "strong legs"
]

TEXT_QUERIES = [f"a dog with {attr}" for attr in ATTRIBUTES]


# ---------------------------------------------------
# 2. GET BREED INFO FROM KG
# ---------------------------------------------------
CORE_FIELDS = [
    "hasOrigin", "hasHeight", "hasWeight", "hasLifespan",
    "hasTemperament", "hasEnergy", "hasTrainability",
    "hasFriendliness", "hasShedding", "hasBarking"
]


def get_breed_info(breed_key):
    breed_uri = EX[breed_key]

    info = {f: "" for f in CORE_FIELDS}
    info["name_vi"] = ""
    info["description_vi"] = ""
    info["traits"] = []

    # TÊN
    for lb in g.objects(breed_uri, RDFS.label):
        if lb.language == "vi":
            info["name_vi"] = str(lb)

    # MÔ TẢ
    for cm in g.objects(breed_uri, RDFS.comment):
        if cm.language == "vi":
            info["description_vi"] = str(cm)

    # CORE FIELDS
    for fld in CORE_FIELDS:
        for obj in g.objects(breed_uri, EX[fld]):
            info[fld] = str(obj)

    # TRAITS
    for pred in g.predicates(breed_uri):
        pred_name = str(pred).split("#")[-1]
        if pred_name not in properties:
            continue

        for obj in g.objects(breed_uri, pred):
            vi, en = "", ""

            for lb in g.objects(obj, RDFS.label):
                if lb.language == "vi":
                    vi = str(lb)

            for cm in g.objects(obj, RDFS.comment):
                if cm.language == "en":
                    en = str(cm)

            info["traits"].append({
                "uri": obj,
                "property_vi": properties[pred_name],
                "value_vi": vi,
                "value_en": en.lower(),
                "match": False
            })

    return info


# ---------------------------------------------------
# 3. TOP-5 MATCH TRONG KG (STRICT MATCH)
# ---------------------------------------------------
def evaluate_match(breed_key, top5):
    matches = []

    # TRAIT LOOKUP (24 → Trait node)
    trait_lookup = {}

    q = """
    SELECT ?b ?b_vi ?trait ?vi ?en WHERE {
        ?b a ex:DogBreed .
        ?b rdfs:label ?b_vi .
        FILTER(lang(?b_vi)='vi')
        ?b ?p ?trait .
        ?trait a ex:Trait .
        OPTIONAL { ?trait rdfs:label ?vi . FILTER(lang(?vi)='vi') }
        OPTIONAL { ?trait rdfs:comment ?en . FILTER(lang(?en)='en') }
    }
    """

    res = g.query(q, initNs={"ex": EX, "rdfs": RDFS})

    for b, b_vi, trait_uri, vi, en in res:
        if en:
            en_low = str(en).lower()
            trait_lookup[en_low] = {
                "trait_uri": trait_uri,
                "trait_vi": str(vi) if vi else "",
                "trait_en": en_low,
                "breed_vi": str(b_vi)
            }

    # STRICT MATCH: feat_en == trait_en
    for feat, score in top5:
        feat_en = feat.lower()

        if feat_en in trait_lookup:
            t = trait_lookup[feat_en]
            matches.append({
                "feature": feat,
                "score": score,
                **t
            })

    return matches, trait_lookup


# ---------------------------------------------------
# 4. MAIN VIEW
# ---------------------------------------------------
def index(request):
    context = {}

    if request.method == "POST" and request.FILES.get("image"):

        # SAVE IMAGE
        fs = FileSystemStorage()
        file = request.FILES["image"]
        filename = fs.save(file.name, file)
        file_path = fs.path(filename)
        context["image_url"] = fs.url(filename)

        # CLIP image feature
        img = Image.open(file_path).convert("RGB")
        inputs = clip_processor(images=img, return_tensors="pt").to(device)

        with torch.no_grad():
            img_feat = clip_model.get_image_features(**inputs)

        img_np = img_feat.cpu().numpy()

        # CLASSIFICATION
        pred_idx = classifier.predict(img_np)[0]
        prob = classifier.predict_proba(img_np)[0][pred_idx]
        breed = CLASS_NAMES[pred_idx]

        context["result"] = breed
        context["confidence"] = f"{prob * 100:.2f}%"

        # CLIP text feature
        txt_inputs = clip_processor(text=TEXT_QUERIES, return_tensors="pt", padding=True).to(device)

        with torch.no_grad():
            txt_feat = clip_model.get_text_features(**txt_inputs)

        img_norm = img_feat / img_feat.norm(dim=-1, keepdim=True)
        txt_norm = txt_feat / txt_feat.norm(dim=-1, keepdim=True)

        sim = (100.0 * img_norm @ txt_norm.T).softmax(dim=-1)
        probs = sim[0].cpu().numpy()

        # TOP 5
        feature_scores = sorted(
            [(ATTRIBUTES[i], float(p * 100)) for i, p in enumerate(probs)],
            key=lambda x: x[1],
            reverse=True
        )

        top5 = feature_scores[:5]
        context["features_json"] = json.dumps({f: round(s, 2) for f, s in top5})

        # KG INFO
        breed_info = get_breed_info(breed)

        # STRICT MATCH
        matches, trait_lookup = evaluate_match(breed, top5)

        # ONLY COUNT MATCH FOR THIS BREED
        breed_specific_matches = [
            m for m in matches if m["breed_vi"] == breed_info["name_vi"]
        ]

        model_part = prob * 100
        kg_percent = (len(breed_specific_matches) / 5) * 100

        score = 0.7 * model_part + 0.3 * kg_percent
        score = min(100, score)

        context["final_score"] = round(score, 2)
        context["breed_info"] = breed_info

        # MARK ✔ MATCH IN RIGHT PANEL
        match_uris = {m["trait_uri"] for m in breed_specific_matches}
        for t in breed_info["traits"]:
            if t["uri"] in match_uris:
                t["match"] = True

        # ---------------------------------------
        # EXPLANATION CLIP + KG
        # ---------------------------------------
        lines = []
        lines.append("🔎 Giải thích dựa trên **CLIP + KG**:")
        lines.append(f"\nMô hình dự đoán: **{breed}** ({model_part:.2f}%).")
        lines.append(f"\nCLIP xác nhận **{len(breed_specific_matches)}/5 đặc trưng quan trọng** khớp với giống này:")

        for m in breed_specific_matches:
            lines.append(
                f"- “{m['feature']}” (~{m['score']:.1f}%) → khớp với **{m['trait_vi']}** "
                f"(KG – {m['breed_vi']})"
            )

        # FULL TOP-5 DETAILS
        lines.append("\n🔍 Giải thích từng đặc trưng (TOP-5):\n")

        for feat, score_f in top5:
            feat_en = feat.lower()

            if feat_en in trait_lookup:
                t = trait_lookup[feat_en]
                is_match = any(m["trait_en"] == feat_en for m in breed_specific_matches)
                check = "✓ match" if is_match else ""

                lines.append(
                    f"- “{feat}” (~{score_f:.1f}%) → **{t['trait_vi']}** "
                    f"(KG – {t['breed_vi']}) {check}"
                )
            else:
                lines.append(f"- “{feat}” (~{score_f:.1f}%) → ❌ không có trong KG")

        # WEIGHTED SCORE FORMULA
        lines.append("\n📌 **Công thức tính trọng số:**")
        lines.append(f"Điểm cuối = 70% × {model_part:.2f}% + 30% × {kg_percent:.2f}%")
        lines.append(f"= 0.7 × {model_part:.2f}% + 0.3 × {kg_percent:.2f}%")
        lines.append(f"= **{score:.2f}%**")

        lines.append(f"\n→ **Điểm quyết định cuối cùng: {score:.2f}%**.")
        
        context["explanation"] = "\n".join(lines)

        warning_message = ""
        if score < 50:
            warning_message = (
                "<b>Mô hình không tự tin với dự đoán này.</b><br>"
                "• Hình ảnh có thể không rõ hoặc góc chụp chưa tốt.<br>"
                "• Hoặc mô hình thiếu dữ liệu cho giống này.<br>"
                "• Gợi ý: thử upload ảnh sáng rõ, mặt chó nhìn trực diện."
            )

        context["warning"] = warning_message

    return render(request, "index.html", context)
