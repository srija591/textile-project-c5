import io
import os
import numpy as np
from PIL import Image
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from tensorflow.keras.preprocessing import image as keras_image
from tensorflow.keras.applications.efficientnet import preprocess_input
from tensorflow.keras.models import load_model
from groq import Groq
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from dotenv import load_dotenv
import tensorflow as tf
import keras

load_dotenv()

app = FastAPI()

MODEL = None
VECTORSTORE = None
CLIENT = None
CLASS_NAMES = ['Bandhani', 'Ikat', 'Kalamkari', 'Leheriya', 'Madhubani', 'Patola', 'Pichwai']

@app.on_event("startup")
async def startup_event():
    global MODEL, VECTORSTORE, CLIENT

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY not found. Please set it in your .env file.")
    CLIENT = Groq(api_key=api_key)

    if os.path.exists("textilemodel.h5"):
        MODEL = load_model("textilemodel.h5")
        print("Loaded ML Model.")
    else:
        print("WARNING: textilemodel.h5 not found in current directory.")

    if os.path.exists("ragdb"):
        embedding_model = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
        VECTORSTORE = Chroma(persist_directory="ragdb", embedding_function=embedding_model)
        print("Loaded RAG database.")
    else:
        print("WARNING: ragdb not found in current directory.")

@app.get("/")
async def read_index():
    return FileResponse('index.html')

@app.get("/style.css")
async def read_css():
    return FileResponse('style.css')

@app.get("/script.js")
async def read_js():
    return FileResponse('script.js')

def preprocess_image(img):
    img = img.resize((260, 260))
    img_array = np.array(img).astype('float32')
    img_array = np.expand_dims(img_array, axis=0)
    img_array = preprocess_input(img_array)
    return img_array

def get_docs(textile):
    if not VECTORSTORE: return []
    return VECTORSTORE.similarity_search(textile, k=3)

def generate_answer(textile):
    docs = get_docs(textile)
    context = "\n\n".join([d.page_content for d in docs]) if docs else "No RAG knowledge base loaded."

    prompt = f"""You are a textile expert.
STRICT RULES:
- Use ONLY the context
- DO NOT skip any information
- DO NOT return empty fields
- If field not found, try to extract closest matching text

Context:
{context}

Return STRICT format:
Motif: <text>
Region: <text>
History: <full paragraph>
"""
    response = CLIENT.chat.completions.create(
        model="llama-3.3-70b-versatile",
        temperature=0,
        messages=[{"role": "user", "content": prompt}]
    )
    text = response.choices[0].message.content.strip()

    motif = region = history = ""
    lines = text.split("\n")
    for i, line in enumerate(lines):
        line_lower = line.lower()
        if "motif" in line_lower:
            parts = line.split(":", 1)
            if len(parts) > 1: motif = parts[1].strip()
        elif "region" in line_lower:
            parts = line.split(":", 1)
            if len(parts) > 1: region = parts[1].strip()
        elif "history" in line_lower:
            parts = line.split(":", 1)
            if len(parts) > 1: history = parts[1].strip()
            for j in range(i+1, len(lines)):
                if ":" in lines[j]: break
                history += " " + lines[j].strip()

    if motif == "": motif = "Not found in context"
    if region == "": region = "Not found in context"
    if history == "": history = context[:300]

    return motif, region, history

@app.post("/predict")
async def predict_endpoint(file: UploadFile = File(...)):
    contents = await file.read()
    img = Image.open(io.BytesIO(contents))

    if not MODEL:
        return JSONResponse(status_code=500, content={"error": "Model not loaded. Ensure textilemodel.h5 exists in this directory."})

    img_array = preprocess_image(img)
    preds = MODEL.predict(img_array)[0]
    idx = np.argmax(preds)
    confidence = float(preds[idx]) * 100
    textile = CLASS_NAMES[idx]

    if confidence < 50:
        textile = "Unknown"

    motif, region, history = "", "", ""
    if textile != "Unknown":
        motif, region, history = generate_answer(textile)

    return {
        "textile": textile,
        "confidence": confidence,
        "motif": motif,
        "region": region,
        "history": history
    }