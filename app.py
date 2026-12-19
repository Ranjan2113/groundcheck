from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import uvicorn
from checker import ROOT, check, engine

app = FastAPI(docs_url=None, redoc_url=None)


class Request(BaseModel):
    reference: str = Field(max_length=6000)
    answer: str = Field(max_length=4000)
    required: list[str] = Field(default_factory=list, max_length=12)


@app.post("/check")
def review(data: Request):
    try:
        return check(**data.model_dump())
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


app.mount("/", StaticFiles(directory=ROOT / "web", html=True))

if __name__ == "__main__":
    engine()
    uvicorn.run(app, host="127.0.0.1", port=8042)
