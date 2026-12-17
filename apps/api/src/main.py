import os, uuid, jwt
from io import BytesIO

from dotenv import load_dotenv
import qrcode
from fastapi import FastAPI, Request, Depends, HTTPException, Path
from fastapi.responses import StreamingResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pwdlib import PasswordHash
from pydantic import BaseModel
from datetime import datetime, timedelta, timezone
load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
EXPIRE_MINUTES = int(os.getenv("EXPIRE_MINUTES", 1200))

app = FastAPI()
hasher = PasswordHash.recommended()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

#dummy users for analyst without databases
users = {"analyst" : hasher.hash("chelymeyy")}
revoked_tokens: set[str] = set()
notes: list[dict] = []

class NoteIn(BaseModel):
    title: str
    content: str


# function
def unauthorized(detail: str):
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})

def get_payload(token: str = Depends(oauth2_scheme)) -> dict:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.InvalidTokenError:
        raise unauthorized("Token tidak valid atau kedaluwarsa")
    if not payload.get("jti") or not payload.get("sub"):
        raise unauthorized("Token tidak valid atau kedaluwarsa")
    if payload["jti"] in revoked_tokens:
        raise unauthorized("Token sudah logout")
    return payload


def current_user(payload: dict = Depends(get_payload)) -> str:
    return payload["sub"]


@app.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends()):
    hashed = users.get(form.username)
    if not hashed or not hasher.verify(form.password, hashed):
        raise unauthorized("Username atau password salah")
    payload = {
        "sub": form.username,
        "jti": str(uuid.uuid4()),  # ID unik tiap token
        "exp": datetime.now(timezone.utc) + timedelta(minutes=EXPIRE_MINUTES),
    }
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return {"access_token": token, "token_type": "bearer"}


@app.post("/logout")
def logout(payload: dict = Depends(get_payload)):
    revoked_tokens.add(payload["jti"])
    return {"message": "Logout berhasil"}


@app.get("/notes")
def list_notes(user: str = Depends(current_user)):
    return [n for n in notes if n["owner"] == user]


@app.post("/notes", status_code=201)
def create_note(note: NoteIn, user: str = Depends(current_user)):
    data = {"id": len(notes) + 1, "owner": user, **note.model_dump()}
    notes.append(data)
    return data


@app.get("/specimens/{specimen_id}/qrcode", response_class=StreamingResponse)
def specimen_qrcode(specimen_id: str = Path(min_length=1, max_length=64),user: str = Depends(current_user)):
    qr = qrcode.QRCode(box_size=10, border=4)
    qr.add_data(f"https://%s/specimens/{specimen_id}"%(BASE_URL))
    qr.make(fit=True)

    image = qr.make_image(fill_color="black", back_color="white")
    output = BytesIO()
    image.save(output, format="PNG")
    output.seek(0)

    return StreamingResponse(output,media_type="image/png",headers={"Cache-Control": "no-store"},)