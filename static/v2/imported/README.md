# Imported English course source assets

These files are preserved from feature/english-course-complete (source commit 91c4a035278b6ada404dc02b852b3dd2121ac13c) for controlled migration into the V2 course.

They are intentionally NOT loaded by templates/v2/today.html. The original scripts bind to legacy DOM IDs and legacy localStorage keys; loading them directly would create duplicate UI and split progress. V2 integration must extract reusable content, normalize it into the cumulative word registry, and keep the existing V2 progress IDs stable.

Included: A2 and A2 extensions, B1-C2 course content, grammar, foundations, dialogues, listening, writing, daily practice, exams, games, path, SRS, certificates, vocabulary registry, and unit examples.
