"""Legacy English-course progress and learning routes."""
import json


def register_legacy_english_routes(
    app, database, models, Request, Session, Depends, Form, UploadFile, File,
    JSONResponse, RedirectResponse, get_current_user, realtime, english_data,
):
    """Register English-course APIs while preserving per-user access checks."""
    # Полный прогресс нового интерактивного курса хранится отдельно для каждого аккаунта.
    ENGLISH_COURSE_PROGRESS_KEYS = {
        "familyCenterEnglishA0_v1",
        "familyCenterEnglishReading_v1",
        "familyCenterEnglishVocab_v1",
        "familyCenterEnglishGrammarA1_v1",
        "familyCenterEnglishDialogsA1_v1",
        "familyCenterEnglishUnitsA1_v1",
        "familyCenterEnglishDailyPlan_v1",
        "familyCenterEnglishDailyHistory_v1",
        "familyCenterEnglishStats_v1",
        "familyCenterEnglishExams_v1",
        "familyCenterEnglishCertificateName_v1",
        "familyCenterEnglishListeningA0_v1",
        "familyCenterEnglishListeningA1_v1",
    }
    
    
    @app.get("/api/english/progress")
    def get_english_course_progress(request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return JSONResponse({"error": "authentication_required"}, status_code=401)
        if not user.show_english:
            return JSONResponse({"error": "english_access_disabled"}, status_code=403)
        row = db.query(models.EnglishCourseSnapshot).filter(
            models.EnglishCourseSnapshot.user_id == user.id
        ).first()
        if not row:
            return {"revision": 0, "updated_at": None, "progress": {}}
        try:
            payload = json.loads(row.payload_json or "{}")
            if not isinstance(payload, dict):
                payload = {}
        except (TypeError, ValueError):
            payload = {}
        return {
            "revision": int(row.revision or 1),
            "updated_at": row.updated_at.isoformat() if row.updated_at else None,
            "progress": payload,
        }
    
    
    @app.put("/api/english/progress")
    async def put_english_course_progress(request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return JSONResponse({"error": "authentication_required"}, status_code=401)
        if not user.show_english:
            return JSONResponse({"error": "english_access_disabled"}, status_code=403)
        raw = await request.body()
        if len(raw) > 512 * 1024:
            return JSONResponse({"error": "payload_too_large"}, status_code=413)
        try:
            body = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            return JSONResponse({"error": "invalid_json"}, status_code=400)
        if not isinstance(body, dict) or not isinstance(body.get("progress"), dict):
            return JSONResponse({"error": "invalid_payload"}, status_code=400)
        try:
            expected_revision = int(body.get("revision", 0))
        except (TypeError, ValueError):
            return JSONResponse({"error": "invalid_revision"}, status_code=400)
        progress = body["progress"]
        if set(progress) - ENGLISH_COURSE_PROGRESS_KEYS:
            return JSONResponse({"error": "unknown_progress_key"}, status_code=400)
        try:
            encoded = json.dumps(progress, ensure_ascii=False, separators=(",", ":"))
        except (TypeError, ValueError):
            return JSONResponse({"error": "invalid_progress_data"}, status_code=400)
        if len(encoded.encode("utf-8")) > 500 * 1024:
            return JSONResponse({"error": "payload_too_large"}, status_code=413)
    
        row = db.query(models.EnglishCourseSnapshot).filter(
            models.EnglishCourseSnapshot.user_id == user.id
        ).first()
        if row:
            if int(row.revision or 1) != expected_revision:
                try:
                    current = json.loads(row.payload_json or "{}")
                except (TypeError, ValueError):
                    current = {}
                return JSONResponse({
                    "error": "revision_conflict",
                    "revision": int(row.revision or 1),
                    "updated_at": row.updated_at.isoformat() if row.updated_at else None,
                    "progress": current if isinstance(current, dict) else {},
                }, status_code=409)
            row.payload_json = encoded
            row.revision = int(row.revision or 1) + 1
            row.updated_at = realtime.now_msk()
        else:
            if expected_revision != 0:
                return JSONResponse({"error": "revision_conflict", "revision": 0, "progress": {}}, status_code=409)
            row = models.EnglishCourseSnapshot(
                user_id=user.id,
                payload_json=encoded,
                revision=1,
                updated_at=realtime.now_msk(),
            )
            db.add(row)
        db.commit()
        db.refresh(row)
        return {
            "status": "ok",
            "revision": int(row.revision),
            "updated_at": row.updated_at.isoformat() if row.updated_at else None,
        }
    
    
    # --- МОДУЛЬ 4: АНГЛИЙСКИЙ ЯЗЫК И ПРОФИЛЬ ---
    @app.post("/english/answer")
    def english_answer(request: Request, word_id: int = Form(...), is_correct: int = Form(...), mode: str = Form("quiz"), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if user and user.show_english:
            prog = db.query(models.UserEnglishProgress).filter(models.UserEnglishProgress.user_id == user.id, models.UserEnglishProgress.word_id == word_id).first()
            if not prog:
                prog = models.UserEnglishProgress(user_id=user.id, word_id=word_id, correct_count=0, error_count=0)
                db.add(prog)
            if mode == "card_master":
                prog.is_mastered = True
                prog.correct_count = max(prog.correct_count, 3)
            elif is_correct == 1:
                prog.correct_count += 1
                if mode == "mistakes":
                    prog.error_count = max(prog.error_count - 1, 0)
                if prog.correct_count >= 4:
                    prog.is_mastered = True
            else:
                prog.error_count += 1
                prog.correct_count = max(prog.correct_count - 1, 0)
                if prog.error_count >= 2:
                    prog.is_mastered = False
            prog.last_practiced = realtime.now_msk()
            db.commit()
        return {"status": "ok"}
    
    @app.post("/english/unlock_next")
    def unlock_next_english(request: Request, next_level: str = Form(...), next_block: int = Form(1), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if user and user.show_english and next_level in ("A0", "A1", "A2", "B1", "B2", "C1", "C2") and 1 <= next_block <= 100:
            lvl = db.query(models.UserEnglishLevel).filter(models.UserEnglishLevel.user_id == user.id).first()
            if lvl:
                lvl.unlocked_level = next_level
                lvl.unlocked_block = next_block
                db.commit()
        return RedirectResponse(url="/?tab=english", status_code=303)
    
    @app.post("/english/import")
    async def import_english_words(request: Request, level: str = Form("B1"), block_num: int = Form(1), words_text: str = Form(""), words_file: UploadFile = File(None), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if user and user.show_english:
            if level not in english_data.LEVEL_ORDER or not 1 <= block_num <= 100 or len(words_text or "") > 100000:
                return RedirectResponse(url="/?tab=english", status_code=303)
            combined = words_text or ""
            if words_file and words_file.filename:
                raw = await words_file.read(1024 * 1024 + 1)
                if len(raw) > 1024 * 1024:
                    return RedirectResponse(url="/?tab=english", status_code=303)
                combined += "\n" + raw.decode("utf-8", errors="ignore")
            if len(combined) <= 100000:
                english_data.parse_and_import_words(combined, level, block_num, db)
        return RedirectResponse(url="/?tab=english", status_code=303)

    return {
        "get_english_course_progress": get_english_course_progress,
        "put_english_course_progress": put_english_course_progress,
        "english_answer": english_answer,
        "unlock_next_english": unlock_next_english,
        "import_english_words": import_english_words,
        "ENGLISH_COURSE_PROGRESS_KEYS": ENGLISH_COURSE_PROGRESS_KEYS,
    }
