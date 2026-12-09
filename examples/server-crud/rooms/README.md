# הרצאה 7 – rooms – CRUD

## הרצה (Windows / VS Code)
1. חלצו את ה-ZIP ופתחו את התיקייה המכילה `app.js` ב-VS Code.
2. הפעילו MySQL. ב-MySQL Workbench פתחו והריצו `schema.sql` (אם הטבלה כבר קיימת אין צורך ליצור מחדש). בסיס הנתונים: `rooms_demo`.
3. העתיקו את `.env.example` לקובץ בשם `.env` באותה תיקייה. ניתן ליצור קובץ כזה דרך VS Code. עדכנו שם משתמש וסיסמת MySQL. אם אין סיסמה השאירו `DB_PASSWORD=`.
4. בטרמינל של VS Code הריצו `npm install` ואז `node app.js`.
5. ב-Postman בחרו Import וייבאו `Postman.collection.json`.
6. הפעילו את הבקשות לפי המספור. אחרי POST העתיקו `insertedId` למשתנה `id` של ה-Collection (או החליפו את `{{id}}` בכתובת). אל תמחקו מוצר/חדר שאינו רשומת הניסוי.
7. להפסקת השרת: Ctrl+C. שני הפרויקטים משתמשים בפורט 3000; הריצו אחד בכל פעם.

## הנתיבים
- GET /api/rooms — כל הרשומות (200)
- GET /api/rooms/:id — רשומה אחת (200 / 400 / 404)
- GET /api/rooms?capacity=30 — מערך מסונן (200)
- POST /api/rooms — הוספה (201)
- PUT /api/rooms/:id — עדכון מלא (200 / 400 / 404)
- DELETE /api/rooms/:id — מחיקה (204 / 400 / 404)
- שגיאת DB במהלך הפעולה: 500.

## חלוקת האחריות
app.js → routes → controllers → models → util/database.js → MySQL

ה-Controller בודק קלט ומחזיר HTTP; ה-Model מכיל SQL עם סימני שאלה. אין מערך נתונים בזיכרון. `affectedRows` משמש לבדיקת קיום רשומה בעדכון ובמחיקה. אין middleware חדש לטיפול בשגיאות (נושא להמשך הקורס).

בדיקת מזהים: Number.isInteger וערך חיובי, כמו בהרצאה. ביישום ייצור כדאי גם להגביל את הערכים לטווח עמודת INT. מחיר DECIMAL עשוי להישלח בתוצאות SELECT כמחרוזת (ברירת המחדל של mysql2).

## הצגה בכיתה – הרחבת תרגיל החדרים מהרצאה 4
- הזכירו את המערך הקודם ב-Controller ואת find(). החדרים Lab A, Room B, Lab C מופיעים כעת בטבלה (schema.sql מכניס אותם אם המזהים פנויים).
- הציגו את util/database.js ו-Model: getAll ו-getById מחליפים גישה למערך.
- הדגימו GET כל החדרים ואז GET לפי מזהה.
- הוסיפו סינון capacity (מספר מקומות מדויק); אותו נתיב GET, ללא שינוי Router.
- הדגימו POST ליצירת חדר, PUT לעדכון שמו וקיבולתו, DELETE למחיקת חדר הניסוי.
- שאלו מדוע GET מחזיר rows ואילו UPDATE/DELETE מחזירים result. מה ההבדל בין 400, 404 ו-500?

הפרויקט שומר על שמות הנתיבים והפונקציות getAllRooms / getRoomById מהתרגיל המקורי ועל middleware הלוג. בסיס נתונים נפרד כדי לא לפגוע בטבלת המוצרים.
