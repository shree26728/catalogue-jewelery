
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.users.models import Shop, User, ApprovalHistory
from app.modules.users.dependencies import get_current_user
from app.modules.users.shop_code import generate_unique_shop_code

from firebase_admin import auth
from firebase_admin.exceptions import FirebaseError

from app.core.firebase import firebase_app
from app.core.firebase_auth import get_current_firebase_user


router = APIRouter(
    prefix="/api/v1/users",
    tags=["Users"]
)


class ShopApprovalRequest(BaseModel):
    remarks: str | None = Field(default=None, max_length=500)

class EmployeeRejectionRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


class ShopRegistrationRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: str = Field(min_length=5, max_length=255)
    mobile_number: str = Field(min_length=10, max_length=20)
    shop_name: str = Field(min_length=2, max_length=200)


class EmployeeRegistrationRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: str = Field(min_length=5, max_length=255)
    mobile_number: str = Field(min_length=10, max_length=20)
    shop_code: str = Field(min_length=5, max_length=20)


@router.post("/shops/register", status_code=status.HTTP_201_CREATED)
def register_shop(
    request: ShopRegistrationRequest,
    firebase_token: dict = Depends(get_current_firebase_user),
    db: Session = Depends(get_db),
):
    firebase_uid = firebase_token.get("uid")

    if not firebase_uid:
        raise HTTPException(
            status_code=401,
            detail="Invalid Firebase user identity"
        )

    # Step 1: Retrieve the latest Firebase user details
    try:
        firebase_user = auth.get_user(
            firebase_uid,
            app=firebase_app
        )

    except FirebaseError:
        raise HTTPException(
            status_code=401,
            detail="Unable to verify Firebase user"
        )

    # Step 2: Verify email
    if not firebase_user.email_verified:
        raise HTTPException(
            status_code=403,
            detail="Please verify your email address before registration"
        )

    # Step 3: Verify phone number
    if not firebase_user.phone_number:
        raise HTTPException(
            status_code=403,
            detail="Please link and verify your mobile number in Firebase"
        )

    # Step 4: Compare Firebase details with registration details
    submitted_email = request.email.strip().lower()
    firebase_email = (firebase_user.email or "").strip().lower()

    submitted_mobile = request.mobile_number.strip()
    firebase_mobile = firebase_user.phone_number.strip()

    if submitted_email != firebase_email:
        raise HTTPException(
            status_code=400,
            detail="Registration email does not match Firebase account"
        )

    if submitted_mobile != firebase_mobile:
        raise HTTPException(
            status_code=400,
            detail="Registration mobile number does not match Firebase account"
        )

    # Step 5: Check whether this Firebase account is already registered
    existing_uid = db.scalar(
        select(User.id).where(User.firebase_uid == firebase_uid)
    )

    if existing_uid:
        raise HTTPException(
            status_code=409,
            detail="This Firebase account is already registered"
        )

    # Step 6: Check duplicate email
    existing_email = db.scalar(
        select(User.id).where(
            func.lower(User.email) == submitted_email
        )
    )

    if existing_email:
        raise HTTPException(
            status_code=409,
            detail="This email address is already registered"
        )

    # Step 7: Check duplicate mobile number
    existing_mobile = db.scalar(
        select(User.id).where(
            User.mobile_number == submitted_mobile
        )
    )

    if existing_mobile:
        raise HTTPException(
            status_code=409,
            detail="This mobile number is already registered"
        )

    try:
        current_time = datetime.now(timezone.utc)

        # Step 8: Create pending shop
        shop = Shop(
            shop_name=request.shop_name.strip(),
            approval_status="PENDING"
        )

        db.add(shop)
        db.flush()

        # Step 9: Create first user as Shop Admin
        new_user = User(
            firebase_uid=firebase_uid,
            full_name=request.full_name.strip(),
            email=submitted_email,
            mobile_number=submitted_mobile,
            shop_id=shop.id,
            role="SHOP_ADMIN",
            approval_status="PENDING",
            email_verified_at=current_time,
            mobile_verified_at=current_time
        )

        db.add(new_user)
        db.flush()

        # Step 10: Record registration history
        history = ApprovalHistory(
            shop_id=shop.id,
            user_id=None,
            action="SUBMITTED",
            performed_by=None,
            remarks="New shop registration submitted"
        )

        db.add(history)

        # Step 11: Save all records together
        db.commit()

        db.refresh(shop)
        db.refresh(new_user)

        return {
            "success": True,
            "message": "Shop registration submitted successfully. Awaiting Main Owner approval.",
            "data": {
                "shop_id": str(shop.id),
                "shop_name": shop.shop_name,
                "shop_code": shop.shop_code,
                "shop_status": shop.approval_status,
                "user_id": str(new_user.id),
                "full_name": new_user.full_name,
                "email": new_user.email,
                "mobile_number": new_user.mobile_number,
                "role": new_user.role,
                "user_status": new_user.approval_status
            }
        }

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Registration conflicts with an existing record. Please check your email and mobile number."
        )

    except Exception:
        db.rollback()
        raise


@router.get("/employees")
def get_employees(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Only approved Shop Admin can view employees
    if current_user.role != "SHOP_ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Shop Admin can view employees"
        )

    # Get employees belonging to the current Shop Admin's shop
    employees = db.scalars(
        select(User)
        .where(
            User.shop_id == current_user.shop_id,
            User.role == "STAFF"
        )
        .order_by(User.created_at.desc())
    ).all()

    return {
        "success": True,
        "message": "Employees retrieved successfully",
        "total_employees": len(employees),
        "data": [
            {
                "user_id": str(employee.id),
                "full_name": employee.full_name,
                "email": employee.email,
                "mobile_number": employee.mobile_number,
                "role": employee.role,
                "approval_status": employee.approval_status,
                "shop_id": str(employee.shop_id),
                "created_at": employee.created_at
            }
            for employee in employees
        ]
    }

@router.post("/employees/{employee_id}/approve")
def approve_employee(
    employee_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "SHOP_ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Shop Admin can approve employees"
        )

    try:
        employee = db.scalar(
            select(User)
            .where(User.id == employee_id)
            .with_for_update()
        )

        if employee is None:
            raise HTTPException(
                status_code=404,
                detail="Employee not found"
            )

        if employee.role != "STAFF":
            raise HTTPException(
                status_code=403,
                detail="Only STAFF accounts can be approved here"
            )

        if employee.shop_id != current_user.shop_id:
            raise HTTPException(
                status_code=403,
                detail="You cannot approve employees from another shop"
            )

        if employee.approval_status != "PENDING":
            raise HTTPException(
                status_code=409,
                detail=f"Employee cannot be approved because status is {employee.approval_status}"
            )

        current_time = datetime.now(timezone.utc)

        employee.approval_status = "APPROVED"
        employee.approved_by = current_user.id
        employee.approved_at = current_time

        history = ApprovalHistory(
            user_id=employee.id,
            shop_id=None,
            action="APPROVED",
            performed_by=current_user.id,
            remarks="Employee approved by Shop Admin"
        )

        db.add(history)
        db.commit()
        db.refresh(employee)

        return {
            "success": True,
            "message": "Employee approved successfully",
            "data": {
                "user_id": str(employee.id),
                "full_name": employee.full_name,
                "role": employee.role,
                "approval_status": employee.approval_status,
                "approved_by": str(current_user.id),
                "approved_at": employee.approved_at
            }
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise

@router.post("/employees/{employee_id}/reject")
def reject_employee(
    employee_id: UUID,
    request: EmployeeRejectionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "SHOP_ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Shop Admin can reject employees"
        )

    try:
        employee = db.scalar(
            select(User)
            .where(User.id == employee_id)
            .with_for_update()
        )

        if employee is None:
            raise HTTPException(
                status_code=404,
                detail="Employee not found"
            )

        if employee.role != "STAFF":
            raise HTTPException(
                status_code=403,
                detail="Only STAFF accounts can be rejected here"
            )

        if employee.shop_id != current_user.shop_id:
            raise HTTPException(
                status_code=403,
                detail="You cannot reject employees from another shop"
            )

        if employee.approval_status != "PENDING":
            raise HTTPException(
                status_code=409,
                detail=f"Employee cannot be rejected because status is {employee.approval_status}"
            )

        current_time = datetime.now(timezone.utc)
        rejection_reason = request.reason.strip()

        if len(rejection_reason) < 3:
            raise HTTPException(
                status_code=422,
                detail="Rejection reason must contain at least 3 characters"
            )

        employee.approval_status = "REJECTED"
        employee.rejected_by = current_user.id
        employee.rejected_at = current_time
        employee.rejection_reason = rejection_reason

        history = ApprovalHistory(
            user_id=employee.id,
            shop_id=None,
            action="REJECTED",
            performed_by=current_user.id,
            remarks=rejection_reason
        )

        db.add(history)
        db.commit()
        db.refresh(employee)

        return {
            "success": True,
            "message": "Employee rejected successfully",
            "data": {
                "user_id": str(employee.id),
                "full_name": employee.full_name,
                "role": employee.role,
                "approval_status": employee.approval_status,
                "rejection_reason": employee.rejection_reason,
                "rejected_by": str(current_user.id),
                "rejected_at": employee.rejected_at
            }
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise

@router.post(
    "/employees/register",
    status_code=status.HTTP_201_CREATED
)
def register_employee(
    request: EmployeeRegistrationRequest,
    firebase_token: dict = Depends(get_current_firebase_user),
    db: Session = Depends(get_db),
):
    firebase_uid = firebase_token.get("uid")

    if not firebase_uid:
        raise HTTPException(
            status_code=401,
            detail="Invalid Firebase user identity"
        )

    # Step 1: Get the latest Firebase user details
    try:
        firebase_user = auth.get_user(
            firebase_uid,
            app=firebase_app
        )
    except FirebaseError:
        raise HTTPException(
            status_code=401,
            detail="Unable to verify Firebase user"
        )

    # Step 2: Verify email
    if not firebase_user.email_verified:
        raise HTTPException(
            status_code=403,
            detail="Please verify your email before registration"
        )

    # Step 3: Verify mobile number is linked to Firebase account
    if not firebase_user.phone_number:
        raise HTTPException(
            status_code=403,
            detail="Please link and verify your mobile number in Firebase"
        )

    # Step 4: Compare submitted details with Firebase
    submitted_email = request.email.strip().lower()
    firebase_email = (firebase_user.email or "").strip().lower()

    submitted_mobile = request.mobile_number.strip()
    firebase_mobile = firebase_user.phone_number.strip()

    if submitted_email != firebase_email:
        raise HTTPException(
            status_code=400,
            detail="Registration email does not match Firebase account"
        )

    if submitted_mobile != firebase_mobile:
        raise HTTPException(
            status_code=400,
            detail="Registration mobile number does not match Firebase account"
        )

    # Step 5: Validate Shop Code and shop approval
    submitted_shop_code = request.shop_code.strip().upper()

    shop = db.scalar(
        select(Shop).where(
            Shop.shop_code == submitted_shop_code,
            Shop.approval_status == "APPROVED"
        )
    )

    if shop is None:
        raise HTTPException(
            status_code=404,
            detail="Invalid Shop Code or shop is not approved"
        )

    # Step 6: Check whether Firebase UID is already registered
    existing_uid = db.scalar(
        select(User.id).where(
            User.firebase_uid == firebase_uid
        )
    )

    if existing_uid:
        raise HTTPException(
            status_code=409,
            detail="This Firebase account is already registered"
        )

    # Step 7: Check duplicate email
    existing_email = db.scalar(
        select(User.id).where(
            func.lower(User.email) == submitted_email
        )
    )

    if existing_email:
        raise HTTPException(
            status_code=409,
            detail="This email address is already registered"
        )

    # Step 8: Check duplicate mobile number
    existing_mobile = db.scalar(
        select(User.id).where(
            User.mobile_number == submitted_mobile
        )
    )

    if existing_mobile:
        raise HTTPException(
            status_code=409,
            detail="This mobile number is already registered"
        )

    try:
        current_time = datetime.now(timezone.utc)

        # Step 9: Create employee as pending STAFF
        new_employee = User(
            firebase_uid=firebase_uid,
            full_name=request.full_name.strip(),
            email=submitted_email,
            mobile_number=submitted_mobile,
            shop_id=shop.id,
            role="STAFF",
            approval_status="PENDING",
            email_verified_at=current_time,
            mobile_verified_at=current_time
        )

        db.add(new_employee)
        db.flush()

        # Step 10: Record employee registration history
        history = ApprovalHistory(
            shop_id=None,
            user_id=new_employee.id,
            action="SUBMITTED",
            performed_by=None,
            remarks="Employee registration submitted"
        )

        db.add(history)

        # Step 11: Save employee and history together
        db.commit()

        db.refresh(new_employee)

        return {
            "success": True,
            "message": "Employee registration submitted successfully. Awaiting Shop Admin approval.",
            "data": {
                "user_id": str(new_employee.id),
                "full_name": new_employee.full_name,
                "email": new_employee.email,
                "mobile_number": new_employee.mobile_number,
                "role": new_employee.role,
                "user_status": new_employee.approval_status,
                "shop_id": str(shop.id),
                "shop_name": shop.shop_name,
                "shop_code": shop.shop_code
            }
        }

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Registration conflicts with an existing record. Please check your email and mobile number."
        )

    except Exception:
        db.rollback()
        raise

@router.get("/health")
def users_health():
    return {
        "success": True,
        "message": "Users module is working"
    }


@router.post("/shops/{shop_id}/approve")
def approve_shop(
    shop_id: UUID,
    request: ShopApprovalRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Only Main Owner can approve shops
    if current_user.role != "OWNER":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the Main Owner can approve shops"
        )

    # Lock the shop row while processing approval
    shop = db.scalar(
        select(Shop)
        .where(Shop.id == shop_id)
        .with_for_update()
    )

    if shop is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shop not found"
        )

    if shop.approval_status != "PENDING":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Shop cannot be approved because its status is {shop.approval_status}"
        )

    try:
        # Find and lock the first Shop Admin
        shop_admins = db.scalars(
            select(User)
            .where(
                User.shop_id == shop.id,
                User.role == "SHOP_ADMIN"
            )
            .with_for_update()
        ).all()

        # A new shop must have exactly one first Shop Admin
        if len(shop_admins) != 1:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Shop must have exactly one Shop Admin before approval"
            )

        shop_admin = shop_admins[0]

        if shop_admin.approval_status != "PENDING":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The Shop Admin is not in PENDING status"
            )

        current_time = datetime.now(timezone.utc)

        # Generate a unique Shop Code
        shop_code = generate_unique_shop_code(db)

        # Approve the shop
        shop.shop_code = shop_code
        shop.approval_status = "APPROVED"
        shop.approved_by = current_user.id
        shop.approved_at = current_time

        # Approve the first Shop Admin
        shop_admin.approval_status = "APPROVED"
        shop_admin.approved_by = current_user.id
        shop_admin.approved_at = current_time

        # Record shop approval history
        shop_history = ApprovalHistory(
            shop_id=shop.id,
            user_id=None,
            action="APPROVED",
            performed_by=current_user.id,
            remarks=request.remarks or "Shop approved by Main Owner"
        )

        # Record Shop Admin approval history
        user_history = ApprovalHistory(
            shop_id=None,
            user_id=shop_admin.id,
            action="APPROVED",
            performed_by=current_user.id,
            remarks="Shop Admin approved along with shop by Main Owner"
        )

        db.add_all([shop_history, user_history])

        # Save shop, Shop Admin and both history records together
        db.commit()

        db.refresh(shop)
        db.refresh(shop_admin)

        return {
            "success": True,
            "message": "Shop and its Shop Admin approved successfully",
            "data": {
                "shop_id": str(shop.id),
                "shop_name": shop.shop_name,
                "shop_code": shop.shop_code,
                "shop_status": shop.approval_status,
                "shop_admin_id": str(shop_admin.id),
                "shop_admin_name": shop_admin.full_name,
                "shop_admin_status": shop_admin.approval_status,
                "approved_at": shop.approved_at
            }
        }

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Shop code conflict. Please retry the approval."
        )

    except Exception:
        db.rollback()
        raise
