# ריצה יומית (אוטומטית, בלי אישור)

ערוצי Buffer (organization "My organization", id 6aafb708220e9efd7eabd768):
- youtube  6b06fd408541f09ecb9e7d6a
- tiktok   6b06fd018541f09ecb9e7a68
(אינסטגרם הוסר מהסדרה ב-28.11.2026 לבקשת עידו: לא מפרסמים לאינסטגרם.)

## שלבים
1. לקרוא SERIES.md, STATE.md ואת כל episodes/*.json. N = "הפרק הבא" ב-STATE.md.
   אם videos/s01eNN.mp4 כבר קיים ו-STATE אומר שפורסם: לעצור (אין כפילויות). אם N > 30: לעצור ולדווח שהעונה נגמרה.
2. לכתוב episodes/s01eNN.json לפי כללי SERIES.md. לבדוק שה-JSON תקין. לעבור על "כללי מעורבות" ב-SERIES.md אחד-אחד לפני רינדור.
3. סביבה: python3 עם numpy ו-playwright (pip install --break-system-packages numpy playwright), ffmpeg, Chrome (channel="chrome"; אם אין: `playwright install chromium` ולהחליף ב-render.py את channel).
4. לרנדר:
   python3 render.py episodes/s01eNN.json videos/s01eNN.mp4
   python3 render.py episodes/s01eNN.json videos/s01eNN_wide.mp4 --wide
   לבדוק ב-ffprobe: 1080x1920 ו-1920x1080, אורך 40 עד 55 שניות (פורמט 2, מפרק 7). אם חורג: לתקן את הפרק ולרנדר שוב. לפתוח את הפריים הראשון (0000.jpg) ולוודא שרואים בו את שורת הכותרת (hook) ואת הודעת הפתיחה, ושהעברית תקינה.
5. אם N מתחלק ב-7: python3 weekly.py videos/week{N/7}.mp4 <7 קובצי ה-wide של השבוע>.
6. לעדכן STATE.md (פרק אחרון, הבא, תקציר, חוטים פתוחים, יומן), commit ו-push ל-main.
7. לוודא שהקישורים מחזירים 200:
   https://raw.githubusercontent.com/idobits261/maklida/main/videos/s01eNN.mp4 (וגם _wide)
8. לפרסם דרך כלי Buffer (create_post, mode "shareNow", schedulingType "automatic"), 2 פוסטים בלבד, שניהם עם הקובץ האנכי:
   - youtube short: metadata.youtube {type:"short", title:"נשלח בטעות | פרק N", categoryId:"24"}
   - tiktok.
   טקסט לשניהם (מפרק 8): "נשלח בטעות | פרק N. <שורת טיזר בלי ספוילר>. פרק חדש כל יום. <שאלה מפלגת אחת, לפי כללי המעורבות ב-SERIES.md>? #סיפורבהודעות #דרמה #מתח #סדרה"
   בלי בקשה מפורשת ללייק/תגובה/שיתוף.
   לא מפרסמים: אינסטגרם, יוטיוב סרטון רגיל (רוחבי) והפרק השבועי המאוחד. את הארוך ביוטיוב עידו מעלה בעצמו פעם בשבוע (החלטה מ-28.11.2026). עדיין מרנדרים את ה-wide ובונים את videos/week{N/7}.mp4 (שלב 5) ודוחפים, כדי שיהיה לו קובץ מוכן; בסיכום לעידו לציין את הקישור לקובץ השבועי כשנבנה.
9. לבדוק ב-list_posts שהשניים במצב sent/sending בלי error. לרשום ביומן ב-STATE.md ולדחוף.
10. אם שלב נכשל: לא לפרסם חלקית בלי לרשום. לרשום ב-STATE.md מה נכשל ולמה, לדחוף, ולדווח לעידו בעברית קצרה.
