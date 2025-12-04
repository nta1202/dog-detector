from rdflib import Graph, Namespace, Literal, RDFS, RDF, OWL, XSD
from owlrl import DeductiveClosure, OWLRL_Semantics

# ======================================================
# 📌 1. Graph + namespace
# ======================================================
g = Graph()
EX = Namespace("http://example.org/dog#")
g.bind("ex", EX)
g.bind("owl", OWL)
g.bind("rdfs", RDFS)

# ======================================================
# 📌 2. OWL CLASSES
# ======================================================
g.add((EX.DogBreed, RDF.type, OWL.Class))
g.add((EX.Trait, RDF.type, OWL.Class))

# ======================================================
# 📌 3. EN → Trait mapping (24 ATTRIBUTES)
# ======================================================
properties_en = {
    # Chihuahua
    "hasEarShape_chi": "large erect ears",
    "hasHeadShape_chi": "apple-shaped head",
    "hasMuzzleType_short": "short muzzle",
    "hasEyeShape_bulging": "bulging round eyes",
    "hasBodyShape_tiny": "tiny fragile body",
    "hasBodySize_small": "very small size",
    "hasTailShape_chi": "arched tail",
    "hasCoatType_chi": "short smooth coat",
    "hasLegType_chi": "slender short legs",

    # Dachshund
    "hasBodyShape_dach": "long elongated body",
    "hasLegType_dach": "very short legs",
    "hasEarShape_dach": "droopy long ears",
    "hasMuzzleType_long": "long muzzle",
    "hasChest_dach": "deep chest",
    "hasFrontLegShape_dach": "curved front legs",
    "hasCoatType_dach": "smooth short coat",
    "hasMuscle_dach": "muscular compact torso",

    # Husky
    "hasAppearance_hus": "wolf-like appearance",
    "hasCoatType_hus": "thick double coat",
    "hasEyeColor_blue": "blue eyes",
    "hasEyeColor2_hetero": "heterochromia eyes",
    "hasBodyShape_hus": "athletic body",
    "hasTailShape_hus": "bushy curled tail",
    "hasEarShape_hus": "pointy erect ears",
    "hasLegType_hus": "strong legs",
}

# ======================================================
# 📌 3b. VI labels map (UI Django)
# ======================================================
properties = {
    "hasAppearance": "Ngoại hình",
    "hasCoatType": "Loại lông",
    "hasEyeColor": "Màu mắt",
    "hasEyeColor2": "Màu mắt thứ 2",
    "hasBodyShape": "Hình dáng cơ thể",
    "hasTailShape": "Hình dạng đuôi",
    "hasEarShape": "Hình dạng tai",
    "hasLegType": "Đặc điểm chân",
    "hasChest": "Ngực",
    "hasFrontLegShape": "Chân trước",
    "hasMuscle": "Cơ bắp",
    "hasHeadShape": "Hình dạng đầu",
    "hasBodySize": "Kích thước cơ thể",
    "hasMuzzleType": "Hình dạng mõm",
    "hasEyeShape": "Hình dạng mắt",
}

# ======================================================
# 📌 4. OWL Object / Datatype Properties
# ======================================================
object_props = list(properties.keys())

for p in object_props:
    g.add((EX[p], RDF.type, OWL.ObjectProperty))
    g.add((EX[p], RDFS.domain, EX.DogBreed))
    g.add((EX[p], RDFS.range, EX.Trait))

# --- FIXED: 14 datatype properties (đồng bộ view.py) ---
datatype_props = [
    "hasOrigin", "hasHeight", "hasWeight", "hasLifespan",
    "hasTemperament", "hasEnergy", "hasTrainability",
    "hasFriendliness", "hasShedding", "hasBarking"
]

for p in datatype_props:
    g.add((EX[p], RDF.type, OWL.DatatypeProperty))
    g.add((EX[p], RDFS.domain, EX.DogBreed))
    g.add((EX[p], RDFS.range, XSD.string))

# ======================================================
# 📌 5. Trait helper
# ======================================================
def add_trait(breed, pred, vi, en_key):
    obj = EX[f"{breed}_{pred}"]

    g.add((EX[breed], EX[pred], obj))
    g.add((obj, RDF.type, EX.Trait))

    g.add((obj, RDFS.label, Literal(vi, lang="vi")))

    if en_key and en_key in properties_en:
        g.add((obj, RDFS.comment, Literal(properties_en[en_key], lang="en")))

# ======================================================
# 📌 6. DATA 3 BREEDS — FULL SYNC 24 ATTRIBUTES
# ======================================================
breeds = {
    "Chihuahua": {
        "label_vi": "Chihuahua",
        "desc_vi": "Giống chó nhỏ nhất thế giới, lanh lợi, tình cảm và rất cảnh giác.",
        "origin": "Mexico",
        "height": "15–23 cm",
        "weight": "1.5–3 kg",
        "lifespan": "12–20 năm",
        "temperament": "Tỉnh táo, thông minh",
        "energy": "Trung bình",
        "trainability": "Khá dễ",
        "friendliness": "Thân thiện",
        "shedding": "Ít",
        "barking": "Khá nhiều",

        "traits": [
            ("hasEarShape", "Tai lớn dựng đứng", "hasEarShape_chi"),
            ("hasHeadShape", "Đầu tròn dạng quả táo", "hasHeadShape_chi"),
            ("hasMuzzleType", "Mõm ngắn", "hasMuzzleType_short"),
            ("hasEyeShape", "Mắt tròn hơi lồi", "hasEyeShape_bulging"),
            ("hasBodyShape", "Thân nhỏ và mảnh", "hasBodyShape_tiny"),
            ("hasBodySize", "Kích thước rất nhỏ", "hasBodySize_small"),
            ("hasTailShape", "Đuôi cong hình cung", "hasTailShape_chi"),
            ("hasCoatType", "Lông ngắn mượt", "hasCoatType_chi"),
            ("hasLegType", "Chân ngắn mảnh", "hasLegType_chi"),
        ]
    },

    "Dachshund": {
        "label_vi": "Chó Xúc Xích (Dachshund)",
        "desc_vi": "Giống chó săn có thân dài, chân rất ngắn, lanh lợi và trung thành.",
        "origin": "Đức",
        "height": "14–19 cm",
        "weight": "7–15 kg",
        "lifespan": "12–16 năm",
        "temperament": "Vui vẻ, trung thành",
        "energy": "Trung bình",
        "trainability": "Tương đối khó",
        "friendliness": "Thân thiện",
        "shedding": "Ít",
        "barking": "Thỉnh thoảng",

        "traits": [
            ("hasBodyShape", "Thân dài đặc trưng", "hasBodyShape_dach"),
            ("hasLegType", "Chân rất ngắn", "hasLegType_dach"),
            ("hasEarShape", "Tai dài rủ xuống", "hasEarShape_dach"),
            ("hasMuzzleType", "Mõm dài", "hasMuzzleType_long"),
            ("hasChest", "Lồng ngực sâu", "hasChest_dach"),
            ("hasFrontLegShape", "Chân trước hơi cong", "hasFrontLegShape_dach"),
            ("hasCoatType", "Lông ngắn sát da", "hasCoatType_dach"),
            ("hasMuscle", "Cơ thể săn chắc", "hasMuscle_dach"),
        ]
    },

    "Husky": {
        "label_vi": "Husky Siberia",
        "desc_vi": "Giống chó kéo xe tuyết nổi tiếng, mạnh mẽ và rất thân thiện.",
        "origin": "Siberia",
        "height": "50–60 cm",
        "weight": "16–27 kg",
        "lifespan": "12–14 năm",
        "temperament": "Thân thiện, hiếu động",
        "energy": "Rất cao",
        "trainability": "Trung bình",
        "friendliness": "Rất thân thiện",
        "shedding": "Rất nhiều",
        "barking": "Ít",

        "traits": [
            ("hasAppearance", "Ngoại hình giống chó sói", "hasAppearance_hus"),
            ("hasCoatType", "Bộ lông dày hai lớp", "hasCoatType_hus"),
            ("hasEyeColor", "Mắt xanh", "hasEyeColor_blue"),
            ("hasEyeColor2", "Mắt hai màu", "hasEyeColor2_hetero"),
            ("hasBodyShape", "Thân hình khỏe mạnh", "hasBodyShape_hus"),
            ("hasTailShape", "Đuôi dày cong tròn", "hasTailShape_hus"),
            ("hasEarShape", "Tai nhọn dựng đứng", "hasEarShape_hus"),
            ("hasLegType", "Chân dài khỏe mạnh", "hasLegType_hus"),
        ]
    }
}

# ======================================================
# 📌 7. Load data vào Graph
# ======================================================
for breed, data in breeds.items():
    breed_uri = EX[breed]

    g.add((breed_uri, RDF.type, EX.DogBreed))
    g.add((breed_uri, RDFS.label, Literal(data["label_vi"], lang="vi")))
    g.add((breed_uri, RDFS.comment, Literal(data["desc_vi"], lang="vi")))

    # --- 14 CORE FIELDS đồng bộ ---
    for field in [
        "origin", "height", "weight", "lifespan",
        "temperament", "energy", "trainability",
        "friendliness", "shedding", "barking"
    ]:
        g.add((breed_uri, EX[f"has{field.capitalize()}"], Literal(data[field], lang="vi")))

    # --- Traits ---
    for pred, vi, en_key in data["traits"]:
        add_trait(breed, pred, vi, en_key)

# ======================================================
# 📌 8. Reasoning OWL-RL
# ======================================================
print("🔍 Running OWL-RL Reasoner...")
DeductiveClosure(OWLRL_Semantics).expand(g)
print("✔ Reasoning Completed!")

# ======================================================
# 📌 9. Export
# ======================================================
g.serialize("dog_ontology.owl", format="xml")
g.serialize("dog_ontology.ttl", format="turtle")
print("📁 Saved: dog_ontology.owl + dog_ontology.ttl")
