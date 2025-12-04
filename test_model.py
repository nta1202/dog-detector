import pickle
import numpy as np
import pprint

# Đường dẫn file .pkl của bạn
MODEL_PATH = "classifier/models/dog_classifier_model.pkl"

with open(MODEL_PATH, "rb") as f:
    model = pickle.load(f)

print("\n============================")
print("🔍 MODEL TYPE")
print("============================")
print(type(model))


print("\n============================")
print("🔍 MODEL FULL STRUCTURE")
print("============================")
pprint.pprint(model.__dict__)


print("\n============================")
print("🔍 MODEL PARAMETERS")
print("============================")
if hasattr(model, "get_params"):
    pprint.pprint(model.get_params())
else:
    print("Model không có get_params() (không phải sklearn model?)")


print("\n============================")
print("🔍 MODEL COEF_ (weights)")
print("============================")
try:
    print("Shape:", model.coef_.shape)
    print(model.coef_)
except:
    print("Không có thuộc tính coef_")


print("\n============================")
print("🔍 MODEL INTERCEPT_ (bias)")
print("============================")
try:
    print("Shape:", model.intercept_.shape)
    print(model.intercept_)
except:
    print("Không có thuộc tính intercept_")


print("\n============================")
print("🔍 MODEL CLASSES_")
print("============================")
try:
    print(model.classes_)
except:
    print("Không có thuộc tính classes_")


print("\n============================")
print("🔍 LIST ALL ATTRIBUTES")
print("============================")
print(dir(model))


print("\n============================")
print("🔍 CHECK IF CONTAINS OTHER OBJECTS")
print("============================")
for key, value in model.__dict__.items():
    print(f"{key}: {type(value)}")
