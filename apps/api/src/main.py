from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

class Chat(BaseModel):
    message: str

chat_history = []

@app.get("/chat")
def chat():
    return chat_history

@app.post("/chat")
def add_chat(chat: Chat):
    chat_history.append(chat.message)
    return {"message":"chat added successfully"}