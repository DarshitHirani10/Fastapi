from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from .database import SessionLocal
from . import models
import os
import uuid
from fastapi import UploadFile, File
from fastapi.responses import JSONResponse
from .models import File as FileModel
from fastapi.responses import FileResponse
from fastapi import HTTPException


app = FastAPI()


# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()



UPLOAD_DIR = "uploads"

@app.post("/upload")
def upload_file(file: UploadFile = File(...), db: Session = Depends(get_db)):
    # Generate unique filename
    unique_filename = str(uuid.uuid4()) + "_" + file.filename
    file_path = os.path.join(UPLOAD_DIR, unique_filename)
    # Save file locally
    with open(file_path, "wb") as buffer:
        buffer.write(file.file.read())
    # Generate download token
    token = str(uuid.uuid4())
    # Save metadata in DB
    db_file = FileModel(
        filename=unique_filename,
        original_name=file.filename,
        size=file.size,
        token=token
    )
    db.add(db_file)
    db.commit()
    db.refresh(db_file)
    return {
        "message": "File uploaded successfully",
        "download_token": token
    }       


@app.get("/download/{token}")
def download_file(token: str, db: Session = Depends(get_db)):
    file_record = db.query(FileModel).filter(FileModel.token == token).first()
    if not file_record:
        raise HTTPException(status_code=404, detail="File not found")
    file_path = os.path.join(UPLOAD_DIR, file_record.filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File missing on server")
    return FileResponse(
        path=file_path,
        filename=file_record.original_name
    )