"""Create a repeatable, non-destructive ExamZHub demonstration dataset."""

import argparse
import importlib.util
import os
import subprocess
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

DEMO_PASSWORD = "Demo@12345"


def use_project_environment():
    venv_python = (
        BACKEND_ROOT / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    )
    if venv_python.is_file():
        current_python = os.path.normcase(os.path.abspath(sys.executable))
        project_python = os.path.normcase(os.path.abspath(venv_python))
        if current_python != project_python:
            print(f"Using project virtual environment: {venv_python}", flush=True)
            result = subprocess.run(
                [str(venv_python), str(Path(__file__).resolve()), *sys.argv[1:]],
                cwd=BACKEND_ROOT,
                check=False,
            )
            raise SystemExit(result.returncode)

    if importlib.util.find_spec("flask") is None:
        print(
            "Flask is not installed for this Python interpreter. "
            "Run Start-ExamZHub.ps1 -SetupOnly, then run this script again.",
            file=sys.stderr,
        )
        raise SystemExit(1)


DEPARTMENTS = (
    ("CSE", "Computer Science and Engineering"),
    ("ECE", "Electronics and Communication Engineering"),
    ("ME", "Mechanical Engineering"),
)

EXAMINERS = (
    ("Aarav Sharma", "aarav.sharma@demo.examzhub.test", "CSE", "9876501001"),
    ("Diya Iyer", "diya.iyer@demo.examzhub.test", "CSE", "9876501002"),
    ("Neel Menon", "neel.menon@demo.examzhub.test", "CSE", "9876501003"),
    ("Priya Nair", "priya.nair@demo.examzhub.test", "ECE", "9876501004"),
    ("Meera Shah", "meera.shah@demo.examzhub.test", "ECE", "9876501005"),
    ("Arjun Das", "arjun.das@demo.examzhub.test", "ECE", "9876501006"),
    ("Vikram Rao", "vikram.rao@demo.examzhub.test", "ME", "9876501007"),
    ("Farah Ali", "farah.ali@demo.examzhub.test", "ME", "9876501008"),
)

STUDENTS = (
    ("Ananya Singh", "ananya.singh@demo.examzhub.test", "DEMO-CSE-101", "CSE", 1, 1),
    ("Rohan Verma", "rohan.verma@demo.examzhub.test", "DEMO-CSE-203", "CSE", 2, 3),
    ("Kavya Joshi", "kavya.joshi@demo.examzhub.test", "DEMO-CSE-305", "CSE", 3, 5),
    ("Ishaan Kapoor", "ishaan.kapoor@demo.examzhub.test", "DEMO-CSE-407", "CSE", 4, 7),
    ("Nisha Patel", "nisha.patel@demo.examzhub.test", "DEMO-ECE-102", "ECE", 1, 2),
    ("Yash Gupta", "yash.gupta@demo.examzhub.test", "DEMO-ECE-204", "ECE", 2, 4),
    ("Sana Khan", "sana.khan@demo.examzhub.test", "DEMO-ECE-306", "ECE", 3, 6),
    ("Aditi Rao", "aditi.rao@demo.examzhub.test", "DEMO-ECE-407", "ECE", 4, 7),
    ("Dev Malhotra", "dev.malhotra@demo.examzhub.test", "DEMO-ME-407", "ME", 4, 7),
    ("Kabir Shah", "kabir.shah@demo.examzhub.test", "DEMO-ME-101", "ME", 1, 1),
)

EXAMS = (
    ("Operating Systems", "CSE", 2, 3, "Slot Creation", ("Aarav Sharma", "Diya Iyer")),
    ("DBMS", "CSE", 3, 5, "Completed", ("Neel Menon",)),
    ("Digital Electronics", "ECE", 2, 4, "Booking Open", ("Priya Nair",)),
    ("Signals and Systems", "ECE", 3, 6, "Booking Open", ("Meera Shah",)),
    ("Engineering Mechanics", "ME", 4, 7, "Booking Open", ("Vikram Rao",)),
)

RUBRIC_ROWS = (
    ("Concepts and fundamentals", 40.0, "Explains core concepts accurately."),
    ("Problem-solving", 40.0, "Applies concepts to the given problem."),
    ("Communication", 20.0, "Communicates the approach clearly."),
)


def create_demo_data():
    from app.extensions import db
    from app.models import (
        Booking,
        Course,
        Department,
        Evaluation,
        EvaluationScore,
        ExaminerAllocation,
        ExaminerProfile,
        Exam,
        Rubric,
        Slot,
        StudentProfile,
        User,
    )

    now = datetime.now().replace(second=0, microsecond=0)
    departments = {}
    for code, name in DEPARTMENTS:
        department = Department.query.filter_by(code=code).first()
        if department is None:
            department = Department(code=code, name=name, is_active=True)
            db.session.add(department)
            db.session.flush()
        departments[code] = department

    course = Course.query.filter_by(code="DEMO101").first()
    if course is None:
        course = Course(
            code="DEMO101",
            name="Departmental Assessment Demonstration",
            description="Shared course record for ExamZHub demonstration exams.",
            status="Active",
        )
        db.session.add(course)
        db.session.flush()

    examiner_users = {}
    for name, email, department_code, phone in EXAMINERS:
        user = User.query.filter_by(email=email).first()
        if user is None:
            user = User(name=name, email=email, role="examiner", is_active=True)
            user.set_password(DEMO_PASSWORD)
            db.session.add(user)
            db.session.flush()
        elif user.role != "examiner":
            raise ValueError(f"{email} already exists with a non-examiner role")

        profile = ExaminerProfile.query.filter_by(user_id=user.id).first()
        if profile is None:
            profile = ExaminerProfile(user_id=user.id)
            db.session.add(profile)
        profile.department = departments[department_code].name
        profile.department_id = departments[department_code].id
        profile.phone = phone
        examiner_users[name] = user

    student_users = {}
    for name, email, roll_no, department_code, year, semester in STUDENTS:
        user = User.query.filter_by(email=email).first()
        if user is None:
            user = User(name=name, email=email, role="student", is_active=True)
            user.set_password(DEMO_PASSWORD)
            db.session.add(user)
            db.session.flush()
        elif user.role != "student":
            raise ValueError(f"{email} already exists with a non-student role")

        profile = StudentProfile.query.filter_by(user_id=user.id).first()
        if profile is None:
            profile = StudentProfile(user_id=user.id)
            db.session.add(profile)
        profile.roll_no = roll_no
        profile.phone = "9876502000"
        profile.department_id = departments[department_code].id
        profile.year = year
        profile.semester = semester
        student_users[name] = user

    exams = {}
    for index, (name, department_code, year, semester, status, examiner_names) in enumerate(EXAMS):
        exam = Exam.query.filter_by(name=name).first()
        if exam is None:
            exam = Exam(
                course_id=course.id,
                department_id=departments[department_code].id,
                year=year,
                semester=semester,
                name=name,
                exam_type="Viva",
                duration=20,
                max_marks=100,
                slot_creation_start=now - timedelta(days=1),
                slot_creation_end=now + timedelta(days=7),
                booking_start=now - timedelta(days=1),
                booking_end=now + timedelta(days=21),
                status=status,
                instructions="Bring your institute ID and be ready to explain your approach.",
            )
            db.session.add(exam)
            db.session.flush()
        exams[name] = exam

        rubric_by_criterion = {
            rubric.criterion: rubric
            for rubric in Rubric.query.filter_by(exam_id=exam.id).all()
        }
        for criterion, marks, description in RUBRIC_ROWS:
            if criterion not in rubric_by_criterion:
                rubric = Rubric(
                    exam_id=exam.id,
                    criterion=criterion,
                    max_marks=marks,
                    weightage=1.0,
                    description=description,
                )
                db.session.add(rubric)
                db.session.flush()
                rubric_by_criterion[criterion] = rubric

        selected_examiners = [examiner_users[examiner_name] for examiner_name in examiner_names]
        for examiner in selected_examiners:
            if examiner not in exam.examiners:
                exam.examiners.append(examiner)
        db.session.flush()

        allocation_marks = 100.0 if len(selected_examiners) == 1 else 100.0 / len(selected_examiners)
        for examiner in selected_examiners:
            allocation = ExaminerAllocation.query.filter_by(
                exam_id=exam.id, examiner_id=examiner.id
            ).first()
            if allocation is None:
                allocation = ExaminerAllocation(
                    exam_id=exam.id,
                    examiner_id=examiner.id,
                    max_marks=allocation_marks,
                )
                db.session.add(allocation)
                if name == "Operating Systems" and examiner.name == "Aarav Sharma":
                    allocation.rubrics = [
                        rubric_by_criterion["Concepts and fundamentals"],
                        rubric_by_criterion["Communication"],
                    ]
                elif name == "Operating Systems" and examiner.name == "Diya Iyer":
                    allocation.rubrics = [
                        rubric_by_criterion["Problem-solving"],
                        rubric_by_criterion["Communication"],
                    ]
                else:
                    allocation.rubrics = list(rubric_by_criterion.values())

        if name == "Operating Systems":
            continue

        examiner = selected_examiners[0]
        if name == "DBMS":
            slot_date = date.today() - timedelta(days=7)
            slot_start, slot_end = time(10, 0), time(10, 20)
            capacity, available_seats, slot_status = 1, 0, "Completed"
        else:
            slot_date = date.today() + timedelta(days=7 + index)
            slot_start, slot_end = time(10, 0), time(10, 20)
            capacity, available_seats, slot_status = 2, 2, "Available"

        slot = Slot.query.filter_by(
            exam_id=exam.id,
            examiner_id=examiner.id,
            date=slot_date,
            start_time=slot_start,
        ).first()
        if slot is None:
            slot = Slot(
                exam_id=exam.id,
                examiner_id=examiner.id,
                date=slot_date,
                start_time=slot_start,
                end_time=slot_end,
                capacity=capacity,
                available_seats=available_seats,
                status=slot_status,
                meeting_link="https://meet.example.test/examzhub-demo",
            )
            db.session.add(slot)
            db.session.flush()

        if name == "DBMS":
            student = student_users["Kavya Joshi"]
            booking = Booking.query.filter_by(
                exam_id=exam.id, student_id=student.id
            ).first()
            if booking is None:
                booking = Booking(
                    student_id=student.id,
                    slot_id=slot.id,
                    exam_id=exam.id,
                    status="Completed",
                    booking_date=now - timedelta(days=8),
                )
                db.session.add(booking)
                db.session.flush()
            evaluation = Evaluation.query.filter_by(booking_id=booking.id).first()
            if evaluation is None:
                evaluation = Evaluation(
                    booking_id=booking.id,
                    student_id=student.id,
                    examiner_id=examiner.id,
                    total_marks=91,
                    remarks="Clear explanations and a strong database design.",
                    evaluation_date=now - timedelta(days=7),
                    status="Submitted",
                )
                db.session.add(evaluation)
                db.session.flush()
                scores = {
                    "Concepts and fundamentals": 38.0,
                    "Problem-solving": 35.0,
                    "Communication": 18.0,
                }
                for criterion, marks in scores.items():
                    db.session.add(
                        EvaluationScore(
                            evaluation_id=evaluation.id,
                            rubric_id=rubric_by_criterion[criterion].id,
                            marks=marks,
                        )
                    )
            exam.results_published = True
            exam.status = "Completed"
            slot.status = "Completed"
            slot.available_seats = 0

    db.session.commit()
    return departments, course, examiner_users, student_users, exams


def main():
    use_project_environment()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database-url",
        help=(
            "SQLAlchemy database URL. Example: sqlite:///examzhub-demo.db "
            "(relative SQLite files live under backend/instance)."
        ),
    )
    args = parser.parse_args()
    if args.database_url:
        os.environ["DATABASE_URL"] = args.database_url

    from app import create_app

    app = create_app()
    with app.app_context():
        try:
            departments, course, examiners, students, exams = create_demo_data()
        except Exception:
            from app.extensions import db

            db.session.rollback()
            raise

        print(f"Demo data is ready in: {app.config['SQLALCHEMY_DATABASE_URI']}")
        print(
            f"Counts: {len(departments)} departments, {len(examiners)} examiners, "
            f"{len(students)} students, 1 course, {len(exams)} exams."
        )
        print(f"Shared demo password: {DEMO_PASSWORD}")
        print("Examiner accounts:")
        for name, email, _, _ in EXAMINERS:
            print(f"  {name}: {email}")
        print("Student accounts:")
        for name, email, *_ in STUDENTS:
            print(f"  {name}: {email}")
        print("Exam states:")
        for name, *_ in EXAMS:
            print(f"  {name}: {exams[name].status}")
        print("DBMS includes a completed, published 91/100 result for Kavya Joshi.")


if __name__ == "__main__":
    main()
