"""Legacy vehicle and maintenance routes."""
import math


def register_legacy_car_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, realtime, get_current_period_label,
):
    """Register vehicle routes without changing their public endpoints."""
    @app.post("/car/settings")
    def update_car_settings(request: Request, car_name: str = Form(...), current_mileage: int = Form(...), last_oil_mileage: int = Form(...), oil_interval: int = Form(7500), work_days: int = Form(15), work_dist_roundtrip: float = Form(75.0), weekend_days: int = Form(15), weekend_dist_per_day: float = Form(20.0), avg_consumption: float = Form(10.5), planned_fuel_price: float = Form(75.0), buffer_percent: float = Form(10.0), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        car = db.query(models.CarProfile).filter(models.CarProfile.family_id == user.family_id).first()
        numeric_values = (work_dist_roundtrip, weekend_dist_per_day, avg_consumption, planned_fuel_price, buffer_percent)
        valid_settings = (
            all(math.isfinite(value) for value in numeric_values)
            and bool(car_name.strip())
            and current_mileage >= 0
            and last_oil_mileage >= 0
            and 1000 <= oil_interval <= 30000
            and 0 <= work_days <= 31
            and 0 <= weekend_days <= 31
            and 0 <= work_dist_roundtrip <= 5000
            and 0 <= weekend_dist_per_day <= 5000
            and 1 <= avg_consumption <= 100
            and 0 < planned_fuel_price <= 10000
            and 0 <= buffer_percent <= 100
        )
        if user and car and valid_settings:
            car.car_name = car_name.strip()
            car.current_mileage = current_mileage
            car.last_oil_mileage = last_oil_mileage
            car.oil_interval = oil_interval
            car.work_days = work_days
            car.work_dist_roundtrip = work_dist_roundtrip
            car.weekend_days = weekend_days
            car.weekend_dist_per_day = weekend_dist_per_day
            car.avg_consumption = avg_consumption
            car.planned_fuel_price = planned_fuel_price
            car.buffer_percent = buffer_percent
            car.last_mileage_check = realtime.now_msk()
            total_km = (work_days * work_dist_roundtrip) + (weekend_days * weekend_dist_per_day)
            liters_needed = (total_km / 100.0) * avg_consumption
            car.fuel_budget_month = round((liters_needed * planned_fuel_price) * (1 + buffer_percent / 100.0), 2)
            db.commit()
        return RedirectResponse(url="/?tab=auto", status_code=303)
    
    @app.post("/car/mileage")
    def update_car_mileage(request: Request, new_mileage: int = Form(...), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        car = db.query(models.CarProfile).filter(models.CarProfile.family_id == user.family_id).first()
        if user and car and new_mileage > 0:
            if new_mileage >= car.current_mileage:
                car.current_mileage = new_mileage
            car.last_mileage_check = realtime.now_msk()
            db.add(models.CarLog(family_id=user.family_id, log_type="mileage", title=f"Еженедельный пробег: {new_mileage} км", mileage_at=car.current_mileage, created_at=realtime.now_msk()))
            db.commit()
        return RedirectResponse(url="/?tab=auto", status_code=303)
    
    @app.post("/car/fuel")
    def add_car_fuel(request: Request, price_per_liter: float = Form(...), amount: float = Form(...), new_mileage: int = Form(0), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        car = db.query(models.CarProfile).filter(models.CarProfile.family_id == user.family_id).first()
        if user and car and math.isfinite(amount) and math.isfinite(price_per_liter) and amount > 0 and price_per_liter > 0 and new_mileage >= 0:
            liters = round(amount / price_per_liter, 2)
            car.fuel_spent_month += amount
            car.maintenance_fund = max(car.maintenance_fund - amount, 0.0) # Списываем из общего фонда Авто
            if new_mileage > car.current_mileage:
                car.current_mileage = new_mileage
                car.last_mileage_check = realtime.now_msk()
            db.add(models.CarLog(family_id=user.family_id, log_type="fuel", title=f"Заправка ({liters} л по {price_per_liter} ₽)", liters=liters, price_per_liter=price_per_liter, amount=amount, mileage_at=car.current_mileage, created_at=realtime.now_msk()))
            db.commit()
        return RedirectResponse(url="/?tab=auto", status_code=303)
    
    @app.post("/car/transfer_remainder")
    def transfer_fuel_remainder(request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        car = db.query(models.CarProfile).filter(models.CarProfile.family_id == user.family_id).first()
        if user and car:
            rem = car.fuel_budget_month - car.fuel_spent_month
            if rem > 0:
                car.maintenance_fund += rem
                car.fuel_spent_month = car.fuel_budget_month
                db.add(models.CarLog(family_id=user.family_id, log_type="transfer", title="Перевод остатка бензина в фонд ТО", amount=rem, mileage_at=car.current_mileage, created_at=realtime.now_msk()))
                db.commit()
        return RedirectResponse(url="/?tab=auto", status_code=303)
    
    @app.post("/car/maintenance")
    async def add_car_maintenance(request: Request, action_type: str = Form(...), title: str = Form(...), amount: float = Form(0.0), new_mileage: int = Form(0), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        car = db.query(models.CarProfile).filter(models.CarProfile.family_id == user.family_id).first()
        allowed_actions = {"deposit", "parts", "oil_change"}
        if user and car and action_type in allowed_actions and math.isfinite(amount) and amount >= 0 and new_mileage >= 0 and title.strip():
            if new_mileage > car.current_mileage:
                car.current_mileage = new_mileage
                car.last_mileage_check = realtime.now_msk()
            if action_type == "deposit":
                car.maintenance_fund += amount
                log_title = f"Пополнение общего фонда Авто: {title}"
                # Автоматически списываем с главного экрана Бюджета в Операции!
                family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
                db.add(models.Transaction(
                    family_id=user.family_id, user_id=user.id, author_name=user.display_name,
                    type="expense", category="Авто", comment=log_title,
                    amount=amount, is_personal=False,
                    period_label=family.current_period or get_current_period_label(),
                    created_at=realtime.now_msk()
                ))
                await realtime.manager.broadcast_to_family(user.family_id, {"type": "budget_updated"})
            elif action_type == "parts":
                car.maintenance_fund = max(car.maintenance_fund - amount, 0.0)
                log_title = f"Запчасти / Ремонт: {title}"
            elif action_type == "oil_change":
                car.last_oil_mileage = car.current_mileage
                car.maintenance_fund = max(car.maintenance_fund - amount, 0.0)
                log_title = f"Замена масла на {car.current_mileage} км"
            db.add(models.CarLog(family_id=user.family_id, log_type=action_type, title=log_title, amount=amount, mileage_at=car.current_mileage, created_at=realtime.now_msk()))
            db.commit()
        return RedirectResponse(url="/?tab=auto", status_code=303)

    return {
        "update_car_settings": update_car_settings,
        "update_car_mileage": update_car_mileage,
        "add_car_fuel": add_car_fuel,
        "transfer_fuel_remainder": transfer_fuel_remainder,
        "add_car_maintenance": add_car_maintenance,
    }
