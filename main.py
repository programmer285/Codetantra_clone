import json
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

app = FastAPI()

class Student(BaseModel):
    rollnumber: str
    email: str
    password: str

@app.get("/")
def home():
    return FileResponse("student_static/login.html")

@app.get("/admin")
def admin_home():
    return FileResponse("admin_static/admin_home.html")

@app.get("/login")
def login(rollnumber: str, email: str, password: str):
    with open("students.json", "r") as f:
        students = json.load(f)

    for student in students:
        if student["rollnumber"] == rollnumber and student["email"] == email and student["password"] == password:
            return FileResponse("student_static/student_home.html")

    raise HTTPException(status_code=404, detail="No user found")

@app.post("/register")
def register(data: Student):
    with open("students.json", "r") as f:
        students = json.load(f)

    new_student = {
        "rollnumber": data.rollnumber,
        "email": data.email,
        "password": data.password
    }

    students.append(new_student)

    with open("students.json", "w") as f:
        json.dump(students, f, indent=4)

    return FileResponse("student_static/student_home.html")

@app.get("/student_home")
def showhome():
    return FileResponse("student_static/student_home.html")



## Admin side server requests ##



@app.get("/admin/editdata")
def admincontrol():
    return FileResponse("admin_static/editdata.html")

@app.get("/admin/getstudentsdata")
def getdata():

    with open("students.json", "r") as f:
        students = json.load(f)

    return students

@app.get("/admin/get/{rollnumber}")
def editdata(rollnumber: str):
    with open("students.json", "r") as f:
        students = json.load(f)

    for student in students:

        if student["rollnumber"] == rollnumber:
            return student

    return {"message": "Student not found"}

@app.post("/admin/edit/{old_rollnumber}")
def changeroll(old_rollnumber: str, data: Student):

    with open("students.json", "r") as f:
        students = json.load(f)

    for student in students:

        if student["rollnumber"] == old_rollnumber:

            student["rollnumber"] = data.rollnumber
            student["email"] = data.email
            student["password"] = data.password

            with open("students.json", "w") as f:
                json.dump(students, f, indent=4)

            return {"message": "Student updated successfully"}


@app.get("/admin/analytics")
def manage_tests():
    return FileResponse("admin_static/testsstatus.html")

@app.post("/changestatus/{test_name}")
async def change_status(test_name: str, request: Request):
    if not test_name.startswith("test") or "/" in test_name or "\\" in test_name or ".." in test_name:
        return JSONResponse({"error": "Invalid test name"}, status_code=400)

    questions_file = Path(test_name) / "questions.json"
    if not questions_file.exists():
        return JSONResponse({"error": "Test not found"}, status_code=404)

    payload = await request.json()
    new_status = payload["status"]

    with open(questions_file, "r") as f:
        data = json.load(f)

    data["status"] = new_status

    with open(questions_file, "w") as f:
        json.dump(data, f, indent=2)

    return JSONResponse({"test": test_name, "status": new_status})


@app.get("/admin/maketest")
def maketest():
    return FileResponse("admin_static/make_test.html")

@app.post("/maketest/{number}")
async def save_quiz(request: Request, number: int):
    Path(f"test{number}").mkdir()
    payload = await request.json()
    status = payload["status"]          
    questions = payload["questions"]

    DATA_FILE = Path(f"test{number}/questions.json")

    if DATA_FILE.exists():
        with open(DATA_FILE, "r") as f:
            existing = json.load(f)
    else:
        existing = {"status": "active", "questions": []}

    existing["status"] = status          
    existing["questions"].extend(questions)

    with open(DATA_FILE, "w") as f:
        json.dump(existing, f, indent=2)

    return JSONResponse({"message": f"Saved {len(questions)} question(s). Status: {status}"})   



## Student side server requests ##



@app.get("/alltests")
def alltests():

    tests = []

    for folder in Path(".").iterdir():

        if folder.is_dir() and folder.name.startswith("test"):

            filename = folder / "questions.json"

            if filename.exists():

                with open(filename, "r") as f:
                    data = json.load(f)

                tests.append({
                    "test": folder.name,
                    "status": data["status"]
                })

    return tests

@app.get("/test")
def student_page():
    return FileResponse("student_static/attempt_test.html")

@app.get("/questions/{number}")
def get_test(number: int):

    questions_FILE = Path(f"test{number}/questions.json")

    if not questions_FILE.exists():
        return JSONResponse({"error": "No test available yet"}, status_code=404)

    with open(questions_FILE, "r") as f:
        data = json.load(f)

    return JSONResponse({
        "status": data["status"],        
        "questions": data["questions"]
    })

@app.post("/submitanswers/{number}")
async def storeanswers(request: Request, number: int):
    payload = await request.json()

    ANSWERS_FILE = Path(f"test{number}/responses.json")
    QUESTIONS_FILE = Path(f"test{number}/questions.json")
    RESULTS_FILE = Path(f"test{number}/results.json")

    rollnumber = list(payload.keys())[0]
    answers = payload[rollnumber]

    if ANSWERS_FILE.exists():
        with open(ANSWERS_FILE, "r") as f:
            data = json.load(f)
    else:
        data = {}

    data[rollnumber] = answers

    with open(ANSWERS_FILE, "w") as f:
        json.dump(data, f, indent=2)

    with open(QUESTIONS_FILE, "r") as f:
        questions = json.load(f)["questions"]

    marks = []
    for i in range(len(questions)):
        if answers[i] == questions[i]["correct"]:
            marks.append(1)
        else:
            marks.append(0)

    if RESULTS_FILE.exists():
        with open(RESULTS_FILE, "r") as f:
            results = json.load(f)
    else:
        results = {}

    results[rollnumber] = marks

    with open(RESULTS_FILE, "w") as f:
        json.dump(results, f, indent=2)


@app.get("/student_analysis")
def analysis():
    return FileResponse("student_static/student_analysis.html")

@app.get("/analysis/{number}/{rollnumber}")
def get_analysis(number: int, rollnumber: str):
    QUESTIONS_FILE = Path(f"test{number}/questions.json")
    RESPONSES_FILE = Path(f"test{number}/responses.json")
    RESULTS_FILE = Path(f"test{number}/results.json")

    if not QUESTIONS_FILE.exists() or not RESPONSES_FILE.exists():
        return JSONResponse({"error": "Test or responses not found"}, status_code=404)

    with open(QUESTIONS_FILE, "r") as f:
        questions = json.load(f)["questions"]

    with open(RESPONSES_FILE, "r") as f:
        all_responses = json.load(f)

    if rollnumber not in all_responses:
        return JSONResponse({"error": "No submission found for this roll number"}, status_code=404)

    marks = []
    if RESULTS_FILE.exists():
        with open(RESULTS_FILE, "r") as f:
            all_results = json.load(f)
        if isinstance(all_results, dict):
            marks = all_results.get(rollnumber, [])

    return JSONResponse({
        "questions": questions,
        "responses": all_responses[rollnumber],
        "marks": marks
    })
