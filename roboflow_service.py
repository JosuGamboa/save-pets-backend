import requests

API_KEY = "rf_ALTEZOHi3oMKSiQgzwq23F0rcMA2"
#Probando otro modelo  para roboflow
MODEL = "coco-128"
VERSION = "1"

URL = f"https://detect.roboflow.com/{MODEL}/{VERSION}?api_key={API_KEY}"

def analizar_imagen(image_bytes):
    response = requests.post(
        URL,
        files={"file": image_bytes}
    )
    return response.json()