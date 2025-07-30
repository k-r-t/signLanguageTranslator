from ultralytics import YOLO
import torch
import numpy as np
import cv2
from pathlib import Path
import os

from PIL import Image
import io

# Get absolute path to model
BASE_DIR = Path(__file__).resolve().parent.parent  # Gets project root
MODEL_PATH = os.path.join(BASE_DIR, 'model', 'best.pt')

def load_model():
    model = YOLO(MODEL_PATH)
    model.eval()
    return model

def preprocess_image(image_file):
    image = Image.open(image_file).convert("RGB")
    image_np = np.array(image)
    return image_np

def predict_with_model(model, image_np):
    with torch.no_grad():
        results = model(image_np)
        # get index of top prediction
        top1_index = results[0].probs.top1
        # get class name from names list using that index
        pred = results[0].names[top1_index]
        return pred

