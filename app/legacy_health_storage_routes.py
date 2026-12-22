"""Legacy health, medicine cabinet, appointments and storage endpoints."""
import math
from datetime import datetime, timedelta


def register_legacy_health_storage_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, realtime, normalize_expiry_date, math_module=math,
    datetime_module=datetime, timedelta_class=timedelta,
):
    @app.post("/health/treatment/add")
    def add_treatment_course(request: Request, patient_name: str = Form(...), medicine_name: str = Form(...), dosage: str = Form(...), interval_hours: float = Form(6.0), last_temp: str = Form(""), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if user and patient_name.strip() and medicine_name.strip() and dosage.strip() and math_module.isfinite(interval_hours) and 0 < interval_hours <= 720:
            next_dt = realtime.now_msk() + timedelta_class(hours=interval_hours)
            db.add(models.ActiveTreatmentCourse(
                family_id=user.family_id, patient_name=patient_name, medicine_name=medicine_name.strip(),
                dosage=dosage.strip(), interval_hours=interval_hours, next_dose_at=next_dt, last_temp=last_temp.strip()
            ))
            db.commit()
        return RedirectResponse(url="/?tab=health", status_code=303)
    
    @app.post("/health/treatment/dose/{tr_id}")
    def give_treatment_dose(tr_id: int, request: Request, temp: str = Form(""), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        tr = db.query(models.ActiveTreatmentCourse).filter(models.ActiveTreatmentCourse.id == tr_id, models.ActiveTreatmentCourse.family_id == user.family_id).first()
        if user and tr and tr.is_active:
            tr.next_dose_at = realtime.now_msk() + timedelta_class(hours=tr.interval_hours)
            if temp.strip():
                tr.last_temp = temp.strip()
            db.commit()
        return RedirectResponse(url="/?tab=health", status_code=303)
    
    @app.post("/health/treatment/stop/{tr_id}")
    def stop_treatment_course(tr_id: int, request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        tr = db.query(models.ActiveTreatmentCourse).filter(models.ActiveTreatmentCourse.id == tr_id, models.ActiveTreatmentCourse.family_id == user.family_id).first()
        if tr:
            tr.is_active = False
            db.commit()
        return RedirectResponse(url="/?tab=health", status_code=303)
    
    @app.post("/health/med/add")
    def add_medicine_item(request: Request, name: str = Form(...), category: str = Form("Прочее"), expiry_date: str = Form(""), quantity_note: str = Form(""), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if user and name.strip():
            db.add(models.MedicineCabinetItem(family_id=user.family_id, name=name.strip(), category=category, expiry_date=normalize_expiry_date(expiry_date), quantity_note=quantity_note.strip()))
            db.commit()
        return RedirectResponse(url="/?tab=health", status_code=303)
    
    @app.post("/health/med/to_shop/{med_id}")
    def medicine_to_shopping(med_id: int, request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        med = db.query(models.MedicineCabinetItem).filter(models.MedicineCabinetItem.id == med_id, models.MedicineCabinetItem.family_id == user.family_id).first()
        if user and med:
            db.add(models.ShoppingItem(family_id=user.family_id, name=med.name, store_name="Аптека", is_base_basket=False))
            db.commit()
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    
    @app.post("/health/med/delete/{med_id}")
    def delete_medicine_item(med_id: int, request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        med = db.query(models.MedicineCabinetItem).filter(models.MedicineCabinetItem.id == med_id, models.MedicineCabinetItem.family_id == user.family_id).first()
        if med:
            db.delete(med)
            db.commit()
        return RedirectResponse(url="/?tab=health", status_code=303)
    
    @app.post("/health/visit/add")
    def add_doctor_visit(request: Request, patient_name: str = Form(...), specialty: str = Form(...), clinic_place: str = Form(""), visit_at: str = Form(...), notes: str = Form(""), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if user and patient_name.strip() and specialty.strip() and visit_at:
            try:
                datetime_module.strptime(visit_at, "%Y-%m-%dT%H:%M")
            except ValueError:
                return RedirectResponse(url="/?tab=health", status_code=303)
            dup = db.query(models.DoctorAppointment).filter(
                models.DoctorAppointment.family_id == user.family_id,
                models.DoctorAppointment.patient_name == patient_name.strip(),
                models.DoctorAppointment.specialty == specialty.strip(),
                models.DoctorAppointment.clinic_place == clinic_place.strip(),
                models.DoctorAppointment.visit_at == visit_at,
                models.DoctorAppointment.notes == notes.strip(),
                models.DoctorAppointment.is_completed == False
            ).first()
            if dup:
                return RedirectResponse(url="/?tab=health", status_code=303)
    
            db.add(models.DoctorAppointment(family_id=user.family_id, patient_name=patient_name, specialty=specialty.strip(), clinic_place=clinic_place.strip(), visit_at=visit_at, notes=notes.strip()))
            db.commit()
        return RedirectResponse(url="/?tab=health", status_code=303)
    
    @app.post("/health/visit/complete/{visit_id}")
    def complete_doctor_visit(visit_id: int, request: Request, doctor_recommendations: str = Form(""), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        v = db.query(models.DoctorAppointment).filter(models.DoctorAppointment.id == visit_id, models.DoctorAppointment.family_id == user.family_id).first()
        if v and not v.is_completed:
            try:
                visit_dt = datetime_module.strptime(v.visit_at, "%Y-%m-%dT%H:%M")
            except (TypeError, ValueError):
                return RedirectResponse(url="/?tab=health", status_code=303)
            # Не разрешаем завершить приём раньше назначенного времени.
            if realtime.now_msk() >= visit_dt:
                v.is_completed = True
                v.doctor_recommendations = doctor_recommendations.strip()
                db.commit()
        return RedirectResponse(url="/?tab=health", status_code=303)
    
    @app.post("/health/checkup/done")
    def complete_checkup(request: Request, member_id: int = Form(...), checkup_code: str = Form(...), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if user:
            member = db.query(models.User).filter(
                models.User.id == member_id,
                models.User.family_id == user.family_id
            ).first()
            if member:
                db.add(models.CheckupHistory(family_id=user.family_id, member_id=member.id, checkup_code=checkup_code, completed_at=realtime.now_msk()))
                db.commit()
        return RedirectResponse(url="/?tab=health", status_code=303)
    
    @app.post("/storage/add")
    def add_storage_item(request: Request, title: str = Form(...), category: str = Form("Сезонное"), location: str = Form(...), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if user and title.strip() and location.strip():
            db.add(models.StorageItem(family_id=user.family_id, title=title.strip(), category=category, location=location.strip()))
            db.commit()
        return RedirectResponse(url="/?tab=storage", status_code=303)
    
    @app.post("/storage/delete/{item_id}")
    def delete_storage_item(item_id: int, request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        st = db.query(models.StorageItem).filter(models.StorageItem.id == item_id, models.StorageItem.family_id == user.family_id).first()
        if st:
            db.delete(st)
            db.commit()
        return RedirectResponse(url="/?tab=storage", status_code=303)
    
    @app.post("/health/med/edit/{med_id}")
    def edit_medicine_item(
        med_id: int, request: Request,
        name: str = Form(...), category: str = Form("Прочее"),
        expiry_date: str = Form(""), quantity_note: str = Form(""),
        db: Session = Depends(database.get_db)
    ):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        med = db.query(models.MedicineCabinetItem).filter(
            models.MedicineCabinetItem.id == med_id,
            models.MedicineCabinetItem.family_id == user.family_id
        ).first()
        if med and name.strip():
            med.name = name.strip()
            med.category = category.strip() or "Прочее"
            med.expiry_date = normalize_expiry_date(expiry_date)
            med.quantity_note = quantity_note.strip()
            db.commit()
        return RedirectResponse(url="/?tab=health", status_code=303)
    
    @app.post("/health/visit/edit/{visit_id}")
    def edit_doctor_visit(
        visit_id: int, request: Request,
        patient_name: str = Form(...), specialty: str = Form(...),
        clinic_place: str = Form(""), visit_at: str = Form(...),
        notes: str = Form(""), db: Session = Depends(database.get_db)
    ):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        v = db.query(models.DoctorAppointment).filter(
            models.DoctorAppointment.id == visit_id,
            models.DoctorAppointment.family_id == user.family_id
        ).first()
        if v and patient_name.strip() and specialty.strip() and visit_at:
            try:
                datetime_module.strptime(visit_at, "%Y-%m-%dT%H:%M")
            except (TypeError, ValueError):
                return RedirectResponse(url="/?tab=health", status_code=303)
            v.patient_name = patient_name.strip()
            v.specialty = specialty.strip()
            v.clinic_place = clinic_place.strip()
            v.visit_at = visit_at
            v.notes = notes.strip()
            db.commit()
        return RedirectResponse(url="/?tab=health", status_code=303)
    
    @app.post("/health/visit/delete/{visit_id}")
    def delete_doctor_visit(visit_id: int, request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        v = db.query(models.DoctorAppointment).filter(
            models.DoctorAppointment.id == visit_id,
            models.DoctorAppointment.family_id == user.family_id
        ).first()
        if v:
            db.delete(v)
            db.commit()
        return RedirectResponse(url="/?tab=health", status_code=303)
    return {
        "add_treatment_course": add_treatment_course,
        "give_treatment_dose": give_treatment_dose,
        "stop_treatment_course": stop_treatment_course,
        "add_medicine_item": add_medicine_item,
        "medicine_to_shopping": medicine_to_shopping,
        "delete_medicine_item": delete_medicine_item,
        "add_doctor_visit": add_doctor_visit,
        "complete_doctor_visit": complete_doctor_visit,
        "complete_checkup": complete_checkup,
        "add_storage_item": add_storage_item,
        "delete_storage_item": delete_storage_item,
        "edit_medicine_item": edit_medicine_item,
        "edit_doctor_visit": edit_doctor_visit,
        "delete_doctor_visit": delete_doctor_visit,
    }
