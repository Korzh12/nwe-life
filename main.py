import os, json
from datetime import date, datetime
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from .db import init_db, add_event, events_for, get_skills, create_skill, skill_checkin, save_snapshot, workout_lifetime_score
from .llm import parse_log, coach, configured

load_dotenv()
app = FastAPI(title="Ihor Boost Life-OS", version="0.1.0")
STATIC = Path(__file__).parent / "static"

@app.on_event("startup")
def startup(): init_db()

@app.get("/")
def home(): return FileResponse(STATIC / "index.html")

app.mount("/static", StaticFiles(directory=STATIC), name="static")

def calc_dashboard(day):
    events = events_for(day)
    sleep = nutrition = workout = cns = None
    workout_status = None
    workout_sets, foods = [], []
    for e in events:
        p=e["payload"]
        if e["kind"]=="sleep": sleep=p.get("score")
        elif e["kind"]=="nutrition":
            foods += p.get("nutrition_entries",[])
            nutrition=p.get("score", nutrition)
        elif e["kind"]=="quick_log":
            foods += p.get("nutrition_entries",[])
            workout_sets += p.get("workout_sets",[])
            if p.get("workout_status"): workout_status=p["workout_status"]
        elif e["kind"]=="workout_status": workout_status=p.get("status")
        elif e["kind"]=="cns": cns=p.get("score")
    workout=workout_lifetime_score()
    skills=get_skills()
    skills_score=(sum(s["score"] for s in skills)/len(skills)) if skills else None
    parts=[(sleep,.25),(nutrition,.25),(workout,.20),(skills_score,.15),(cns,.15)]
    available=sum(w for v,w in parts if v is not None)
    base=(sum(v*w for v,w in parts if v is not None)/available) if available else None
    correction=0
    if cns is not None and base is not None:
        correction=max(-5,min(5,(cns-base)*.05))
    overall=max(0,min(100,base+correction)) if base is not None else None
    result={"date":day,"sleep":sleep,"nutrition":nutrition,"workout":workout,"skills":skills_score,
            "cns":cns,"overall":round(overall) if overall is not None else None,
            "workout_status":workout_status,"workout_sets":workout_sets,"foods":foods,
            "skills":skills,"events":events,"ai_configured":configured()}
    save_snapshot(day,result)
    return result

@app.get("/api/dashboard")
def dashboard(date: str = None):
    day=date or datetime.now().date().isoformat()
    return calc_dashboard(day)

class QuickLog(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    date: str | None = None
    source: str = "tg_text"

@app.post("/api/quick-log")
async def quick_log(body: QuickLog):
    day=body.date or datetime.now().date().isoformat()
    parsed=await parse_log(body.text,day)
    parsed["source"]=body.source
    add_event(day,"quick_log",parsed)
    return {"ok":True,"parsed":parsed,"dashboard":calc_dashboard(day)}

class SleepInput(BaseModel):
    date: str | None = None
    minutes: int = Field(ge=0,le=1440)
    target_minutes: int = Field(default=480,ge=180,le=720)

@app.post("/api/sleep")
def sleep(body: SleepInput):
    day=body.date or datetime.now().date().isoformat()
    # Smooth score: 100 at target, gradually lower outside a 30-minute tolerance.
    score=max(0,100-abs(body.minutes-body.target_minutes)*0.35)
    add_event(day,"sleep",{"minutes":body.minutes,"target_minutes":body.target_minutes,"score":round(score)})
    return calc_dashboard(day)

class WorkoutStatus(BaseModel):
    date: str | None = None
    status: str
@app.post("/api/workout/status")
def workout_status(body: WorkoutStatus):
    if body.status not in ("done","rest","skip"): raise HTTPException(400,"status must be done, rest or skip")
    day=body.date or datetime.now().date().isoformat()
    add_event(day,"workout_status",{"status":body.status})
    return calc_dashboard(day)

class CNSInput(BaseModel):
    date: str | None = None
    answers: list[int]
@app.post("/api/cns")
def cns(body: CNSInput):
    if len(body.answers)!=9 or any(x<0 or x>100 for x in body.answers):
        raise HTTPException(400,"Нужно ровно 9 оценок от 0 до 100")
    day=body.date or datetime.now().date().isoformat()
    score=round(sum(body.answers)/9)
    add_event(day,"cns",{"answers":body.answers,"score":score})
    return calc_dashboard(day)

class SkillInput(BaseModel):
    name: str = Field(min_length=1,max_length=80)
    cadence: str = "daily"
@app.get("/api/skills")
def skills(): return get_skills()
@app.post("/api/skills")
def add_skill(body: SkillInput):
    if body.cadence not in ("daily","every_other_day","3_per_week","weekly"):
        raise HTTPException(400,"Неизвестная регулярность")
    sid=create_skill(body.name.strip(),body.cadence)
    return {"id":sid,"skills":get_skills()}

class SkillCheckin(BaseModel):
    id:int
    date:str|None=None
    completed:bool=True
@app.post("/api/skills/checkin")
def checkin(body: SkillCheckin):
    day=body.date or datetime.now().date().isoformat()
    score=skill_checkin(body.id,day,body.completed)
    if score is None: raise HTTPException(404,"Навык не найден")
    return {"score":score,"skills":get_skills(),"dashboard":calc_dashboard(day)}

@app.get("/api/coach")
async def coach_endpoint(period:str="day",anchor_date:str|None=None):
    if period not in ("day","week","month","year"): raise HTTPException(400,"invalid period")
    day=anchor_date or date.today().isoformat()
    data=calc_dashboard(day)
    data["period"]=period
    return await coach(data)
