import logging
from sqlalchemy.orm import Session
from app.models.admin_user import AdminUser
from app.models.student import Student
from app.core.security import verify_password

logger = logging.getLogger("app.api")


def authenticate_admin(db: Session, email: str, password: str) -> AdminUser | None:
    admin = db.query(AdminUser).filter(AdminUser.email == email, AdminUser.is_active == True).first()
    if not admin or not verify_password(password, admin.hashed_password):
        return None
    return admin


def authenticate_student(db: Session, email: str, password: str) -> Student | None:
    student = db.query(Student).filter(Student.email == email, Student.is_active == True).first()
    if not student or not student.hashed_password or not verify_password(password, student.hashed_password):
        return None
    return student
