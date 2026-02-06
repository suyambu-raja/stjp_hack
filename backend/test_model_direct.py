from transformers import T5ForConditionalGeneration, T5Tokenizer
import torch
import time
import os

MODEL_NAME = "vennify/t5-base-grammar-correction"
HF_TOKEN = os.getenv("HF_TOKEN")

print("🚀 Loading Model Direct...")
start = time.time()

try:
    tokenizer_kwargs = {"legacy": False}
    if HF_TOKEN:
        tokenizer_kwargs["token"] = HF_TOKEN

    model_kwargs = {
        "torch_dtype": torch.float32,
        "low_cpu_mem_usage": True,
    }
    if HF_TOKEN:
        model_kwargs["token"] = HF_TOKEN

    tokenizer = T5Tokenizer.from_pretrained(MODEL_NAME, **tokenizer_kwargs)
    model = T5ForConditionalGeneration.from_pretrained(MODEL_NAME, **model_kwargs)
    print(f"✅ Model Loaded in {time.time() - start:.2f}s")

    text = "I goed to school yesterday."
    print(f"Input: {text}")

    inputs = tokenizer(text, return_tensors="pt")
    
    # Beam search
    outputs = model.generate(
        inputs.input_ids, 
        max_length=512, 
        num_beams=4, 
        early_stopping=True
    )
    
    corrected = tokenizer.decode(outputs[0], skip_special_tokens=True)
    print(f"Output: {corrected}")

except Exception as e:
    print(f"❌ Error: {e}")
