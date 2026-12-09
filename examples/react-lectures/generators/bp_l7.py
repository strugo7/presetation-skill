# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bp_common import *  # noqa

BUN = "code/bundles/lecture7.js"
ST = "code/stages/"
L7 = [{"sourceId": "lec7"}]


def c7(n):
    return [{"sourceId": "lec7", "locator": "שקף %s" % n}]


S = []
# ------------------------------------------------------------------ start
S.append(slide("cover", "s-start", "cover", "הרצאה 7: מבוא ל-⁠React וחשיבה בקומפוננטות", dark=True,
    kicker="תכנות WEB",
    bullets=B("מתכננים ממשק כעץ של קומפוננטות, ואז כותבים אותו"),
    background=photo("bg-l7-cover"),
    animation={"background": "kenburns"},
    intent={"type": "feel", "energy": 4, "device": "vision"},
    speakerNotes="עד עכשיו כתבנו HTML, CSS ו-⁠JavaScript בנפרד. היום נלמד לחשוב על ממשק כמו על קוביות: כל חלק במסך הוא יחידה עם אחריות משלה. בסוף השיעור תכתבו את הקומפוננטה הראשונה שלכם ותעבירו לה מידע.",
    citations=c7(1)))

S.append(slide("hook", "s-start", "concept", "כמה קומפוננטות יש בדף מוצר אחד?",
    kicker="שאלת פתיחה",
    engagement=quiz("דף מוצר בחנות: תמונה, פרטים, בחירת מידה וכפתור \"הוסף לסל\". כמה קומפוננטות נבנה?",
        [("a", "אחת: זה דף אחד"), ("b", "ארבע: אחת לכל אזור"), ("c", "תלוי באחריות של כל חלק במסך"), ("d", "כמה שיותר, כל תגית בנפרד")],
        "c",
        "המספר נובע מהאחריות: אזור עם תפקיד ברור, שם ברור או שימוש חוזר הוא מועמד לקומפוננטה. נראה את זה בשיטה מסודרת.",
        "כדאי לחשוב: מה האחריות של כל חלק? זה מה שקובע, לא מספר התגיות.",
        cue="לתת לכולם לבחור לפני החשיפה. לחזור לשאלה הזאת בשקף 'איך מזהים קומפוננטות'."),
    intent={"type": "feel", "energy": 4, "device": "question"},
    speakerNotes="אין כאן תשובה של מספר. מי שבחר 'אחת' חושב בדפים, כמו ב-⁠HTML. מי שבחר 'כל תגית' מפרק יותר מדי. היום נלמד כלל אצבע שעוזר להחליט.",
    links=[{"to": "identify", "label": "ישר לכלל האצבע", "kind": "branch"}],
    citations=c7(9)))

S.append(slide("map", "s-start", "agenda", "חמש תחנות. בחרו מאיפה להתחיל",
    kicker="מפת השיעור",
    intent={"type": "do", "energy": 3, "device": "choice"},
    speakerNotes="זו המפה של השיעור. בכיתה נעבור לפי הסדר, אבל כשחוזרים על החומר אפשר לקפוץ לכל תחנה. מכל תחנה יש כפתור 'חזרה למפה', ומקש M מחזיר לכאן מכל מקום.",
    citations=c7(2)))

# ------------------------------------------------------------------ why React
S.append(slide("div-why", "s-why", "divider", "React: ספרייה לבניית ממשקים מקומפוננטות", dark=True,
    kicker="01 · למה React",
    bullets=B("במקום מסך אחד גדול: אוסף יחידות שמרכיבות אותו"),
    background=photo("bg-l7-why"),
    intent={"type": "feel", "energy": 3, "device": "contrast"},
    speakerNotes="React היא ספריית JavaScript. היא לא מחליפה את HTML, CSS ו-⁠JS שלמדנו. היא מארגנת אותם אחרת: לפי חלקים במסך.",
    citations=c7(3)))

S.append(slide("react-is", "s-why", "concept", "שלושה מושגים מחזיקים את כל React",
    kicker="מה זה React",
    exhibit={"type": "diagram", "data": {"kind": "steps", "style": "cards", "items": [
        {"title": "קומפוננטה", "text": "יחידת UI בעלת אחריות ברורה"},
        {"title": "עץ רכיבים", "text": "מבנה היררכי של קומפוננטות"},
        {"title": "JSX", "text": "כתיבת HTML בתוך JavaScript"}]}},
    bullets=B("הערך המוסף: מתכננים את הממשק לפני שכותבים קוד"),
    animation={"build": "steps", "transition": "fade"},
    intent={"type": "know", "energy": 2, "serves": ["know:0"]},
    speakerNotes="שלושת המושגים יחזרו כל השיעור. קומפוננטה היא יחידה, עץ הוא איך היחידות מסודרות, ו-⁠JSX הוא איך כותבים אותן. השאר הוא פרטים.",
    links=[{"to": "history", "label": "קצת היסטוריה", "kind": "detail"}],
    citations=c7(3)))

S.append(slide("history", "s-why", "evidence", "מ-⁠News Feed של פייסבוק ל-⁠React 19",
    kicker="להעמקה · היסטוריה",
    layout="full-exhibit",
    exhibit={"type": "diagram", "data": {"kind": "timeline", "events": [
        {"when": "2011", "label": "שימוש פנימי בפייסבוק"},
        {"when": "2013", "label": "פרסום פומבי v0.3.0"},
        {"when": "2015", "label": "React Native"},
        {"when": "2019", "label": "Hooks בליבת React"},
        {"when": "2024", "label": "React 19"},
        {"when": "2025", "label": "Create React App הוצא משימוש"},
        {"when": "2026", "label": "ללמידה: Vite"}]}},
    bullets=B("פותח על ידי Jordan Walke · היום מתחילים פרויקט עם Vite"),
    animation={"place": {"parent": "react-is", "x": 0.62, "y": 0.3, "scale": 0.2, "rotate": 3}, "build": "steps"},
    links=[{"to": "react-is", "label": "חזרה", "kind": "back"}],
    intent={"type": "know", "energy": 2},
    speakerNotes="לפי השקף של ד\"ר ברזילי, הגרסה היציבה בזמן כתיבת ההרצאה היא React 19.2.7. כדאי לבדוק את הגרסה העדכנית בפקודה npm view react version. מה שחשוב לנו: Create React App כבר לא בשימוש, ולכן נעבוד עם Vite.",
    citations=c7(13)))

S.append(slide("spa", "s-why", "concept", "ב-⁠SPA לחיצה מחליפה קומפוננטה, לא טוענת דף חדש",
    kicker="Single Page Application",
    exhibit={"type": "diagram", "data": {"kind": "steps", "style": "chevrons", "items": [
        {"title": "דף הבית"}, {"title": "רשימה"}, {"title": "פרטים"}]}},
    bullets=B(("ה-⁠HTML הבסיסי", "נשאר בדפדפן"), ("React", "מחליף את הקומפוננטות לפי פעולת המשתמש"),
              ("בפרויקט", "מעבר בין דפים = הצגת קומפוננטה אחרת במסך")),
    animation={"reveals": [{"step": 1, "show": ["bullet:0"]}, {"step": 2, "show": ["bullet:1"]}, {"step": 3, "show": ["bullet:2"]}]},
    intent={"type": "know", "energy": 3, "serves": ["know:0"]},
    speakerNotes="הרעיון: לא כל קליק מחייב טעינה מחדש מהשרת. הדפדפן טוען דף אחד, ו-⁠React מחליף את מה שמוצג בתוכו. זה מה שנותן תחושה של אפליקציה.",
    citations=c7(4)))

S.append(slide("layers", "s-why", "concept", "React חי בשכבת התצוגה ומדבר עם השרת דרך API",
    kicker="מודל שלוש השכבות",
    exhibit={"type": "diagram", "data": {"kind": "layers", "items": [
        {"title": "Presentation / View", "text": "React Components · Custom Hooks · Services (fetch + JSON)"},
        {"title": "Business Logic", "text": "Server API: PHP / Node · חוקים עסקיים · ולידציה"},
        {"title": "Data / Model", "text": "Database · Entities · Persistence"}], "highlight": 0}},
    bullets=B("תצוגה ≠ לוגיקה עסקית ≠ שמירת נתונים", "React מציג, מנהל אינטראקציה ושולח בקשות, אבל לא מחליף את השרת או את המסד"),
    animation={"build": "steps"},
    links=[back_to_map()],
    intent={"type": "know", "energy": 2},
    speakerNotes="זה מתחבר לקורס תכנות השרתים: השרת שבניתם הוא שכבת הלוגיקה. React הוא הצד שמול המשתמש, והוא מדבר עם השרת בבקשות HTTP. לא מערבבים הכול בקומפוננטה אחת.",
    citations=c7(12)))

# ------------------------------------------------------------------ think in components
S.append(slide("div-think", "s-think", "divider", "חושבים כמו אדריכלים: קודם תוכנית, אחר כך קוד", dark=True,
    kicker="02 · חשיבה בקומפוננטות",
    bullets=B("ממסך אחד גדול לעץ של רכיבים"),
    background=photo("bg-l7-think"),
    intent={"type": "feel", "energy": 3, "device": "contrast"},
    speakerNotes="החלק הזה הוא בלי קוד בכלל. מי שמתכנן טוב את העץ, כותב אחר כך קוד פשוט.",
    citations=c7(5)))

S.append(slide("screen-to-tree", "s-think", "process", "ממסך לקומפוננטות בארבעה צעדים",
    kicker="כך מתכננים ממשק React",
    exhibit={"type": "diagram", "data": {"kind": "steps", "style": "numbered", "items": [
        {"title": "מסתכלים על המסך", "text": "ShopCo: תמונה, פרטים, מידה, כפתור"},
        {"title": "מזהים אזורים ואחריות", "text": "Header · ProductGallery · ProductInfo"},
        {"title": "בונים עץ קומפוננטות", "text": "מי מכיל את מי"},
        {"title": "מגדירים ממשק בין רכיבים", "text": "props יורדים, אירועים עולים"}]}},
    animation={"build": "steps"},
    intent={"type": "know", "energy": 3, "serves": ["know:0"]},
    speakerNotes="העקרונות המנחים: מודולריות, אחריות ברורה, שימוש חוזר, גיבוש חזק וצימוד נמוך. נפרק את זה עכשיו צעד אחרי צעד.",
    citations=c7(5)))

S.append(slide("component-is", "s-think", "concept", "קומפוננטה מקבלת מידע, זוכרת מצב ומתארת חלק מהמסך",
    kicker="מהי קומפוננטה",
    exhibit={"type": "diagram", "data": {"kind": "hub", "center": "Component", "items": [
        {"title": "קלט: props", "text": "מידע מבחוץ"},
        {"title": "מצב פנימי: state", "text": "אם נדרש"},
        {"title": "תצוגה: JSX / UI", "text": "מה רואים במסך"}]}},
    bullets=B("פונקציית JavaScript עם אחריות מוגדרת", "לא רק קטע של HTML"),
    animation={"build": "steps"},
    links=[{"to": "ood", "label": "הקשר לעקרונות OOD", "kind": "detail"},
           {"to": "not-class", "label": "קומפוננטה אינה מחלקה", "kind": "detail"}],
    intent={"type": "know", "energy": 3, "serves": ["know:0"]},
    speakerNotes="זו ההגדרה שנחזור אליה. היום נעבוד עם props ועם JSX. את state נכיר בהרצאה הבאה, אבל כבר עכשיו כדאי לדעת שהוא קיים.",
    citations=c7(6)))

S.append(slide("ood", "s-think", "comparison", "אותם עקרונות OOD, יישום חדש ב-⁠React",
    kicker="להעמקה · OOD",
    exhibit={"type": "table", "data": {"columns": ["המושג ב-⁠OOD", "המימוש ב-⁠React"], "rows": [
        ["מודולריות", "פירוק המסך לקומפוננטות בעלות אחריות ברורה"],
        ["הכמסה", "הקומפוננטה מסתירה את ה-⁠state ואת המימוש הפנימי"],
        ["ממשק", "props להעברת נתונים ו-⁠callback לדיווח אירועים"],
        ["גיבוש חזק", "המידע וההתנהגות של אותה אחריות נמצאים יחד"],
        ["צימוד נמוך", "קומפוננטה לא תלויה בפרטי המימוש של אחרות"],
        ["שימוש חוזר והרכבה", "קומפוננטה בנויה מקומפוננטות אחרות ומשתמשים בה עם props שונים"]]}},
    animation={"place": {"parent": "component-is", "x": -0.62, "y": 0.3, "scale": 0.2, "rotate": -3}},
    links=[{"to": "component-is", "label": "חזרה", "kind": "back"}],
    intent={"type": "know", "energy": 2},
    speakerNotes="מי שלמד תכנון מונחה עצמים יזהה הכול. ההבדל הוא שכאן היחידה היא חלק במסך, לא ישות עסקית.",
    citations=c7(7)))

S.append(slide("not-class", "s-think", "comparison", "המחלקה מייצגת נתונים; הקומפוננטות מייצגות חלקי ממשק",
    kicker="להעמקה · קומפוננטה אינה בהכרח מחלקה",
    exhibit={"type": "diagram", "data": {"kind": "compare", "vs": "מול",
        "right": {"title": "Product Class · ישות עסקית", "items": ["Product Name", "Price", "Category", "Quantity"], "tone": "good"},
        "left": {"title": "UI Components · ממשק משתמש", "items": ["ProductCard", "ProductDetails", "ProductForm", "ProductList"], "tone": "good"}}},
    animation={"place": {"parent": "component-is", "x": 0.62, "y": 0.3, "scale": 0.2, "rotate": 3}},
    links=[{"to": "component-is", "label": "חזרה", "kind": "back"}],
    intent={"type": "feel", "energy": 3, "device": "contrast"},
    speakerNotes="ישות אחת, Product, יכולה להופיע בארבע קומפוננטות שונות: כרטיס, פרטים, טופס ורשימה. כל אחת מציגה חלק אחר ומתנהגת אחרת.",
    citations=c7(8)))

S.append(slide("identify", "s-think", "process", "אם לחלק במסך יש אחריות, שם או שימוש חוזר, הוא קומפוננטה",
    kicker="כלל אצבע",
    exhibit={"type": "diagram", "data": {"kind": "steps", "style": "path", "items": [
        "מסתכלים על המסך", "מזהים אזורים ואחריות", "נותנים שם ומגדירים אחריות", "בונים עץ קומפוננטות",
        "מגדירים props", "מחליטים היכן נמצא ה-⁠state", "כותבים קוד"], "highlight": 6}},
    bullets=B("שבעה שלבים, וכתיבת הקוד היא האחרון שבהם"),
    animation={"build": "steps"},
    intent={"type": "know", "energy": 3, "serves": ["know:0"]},
    speakerNotes="שימו לב שכתיבת קוד היא השלב האחרון. כלל האצבע: אם לחלק במסך יש אחריות ברורה, שם ברור או שימוש חוזר, הוא מועמד לקומפוננטה.",
    citations=c7(9)))

S.append(slide("quiz-identify", "s-think", "concept", "איזה חלק הכי מתאים להיות קומפוננטה נפרדת?",
    kicker="בדיקה קצרה",
    engagement=quiz("לפי כלל האצבע, מה הכי מתאים להיות קומפוננטה נפרדת?",
        [("a", "כפתור \"הוסף לסל\" שמופיע בכמה מסכים"), ("b", "צבע הרקע של הדף"),
         ("c", "המספר 2500 שמופיע כמחיר"), ("d", "שם המשתנה product")],
        "a",
        "נכון: יש לו אחריות ברורה (לדווח על הוספה), שם ברור ושימוש חוזר. שלושת התנאים מתקיימים.",
        "צבע, ערך או שם משתנה הם פרטים בתוך קומפוננטה. קומפוננטה היא חלק במסך עם אחריות.",
        cue="אחרי החשיפה: לחזור לשאלת הפתיחה ולשאול שוב כמה קומפוננטות יש בדף המוצר."),
    intent={"type": "do", "energy": 4, "device": "choice"},
    speakerNotes="זה רגע לוודא שכלל האצבע נקלט. אם רבים טועים, לחזור לשקף הקודם.",
    citations=c7(9)))

S.append(slide("product-tree", "s-think", "evidence", "דף המוצר כעץ: לכל צומת תפקיד אחד",
    kicker="דוגמה · פירוק דף מוצר",
    layout="full-exhibit",
    exhibit={"type": "image", "ref": "tree-product-page",
             "caption": "עץ הקומפוננטות הוא כלי תכנון: מי מכיל את מי, מה האחריות, איזה מידע מקבלים ואילו אירועים מפעילים"},
    intent={"type": "know", "energy": 3, "serves": ["know:0"]},
    speakerNotes="ProductPage מחזיקה את הכול. ProductInfo מאגדת את פרטי המוצר והפעולות, ו-⁠ProductGallery אחראית על התמונות. מתחת ל-⁠ProductInfo: פרטים, בחירת מידה וכפתור. הכפתור מסומן בכתום כי הוא מדווח על אירוע, ועל זה נדבר בהרצאה הבאה.",
    citations=c7(10)))

S.append(slide("parent-child", "s-think", "concept", "מידע עובר מהאב אל הילד, לא להפך",
    kicker="תרשים זרימה · כיצד קומפוננטה מקבלת מידע",
    exhibit={"type": "image", "ref": "flow-parent-child", "side": "left"},
    bullets=B("הילד אינו \"מחפש\" מידע בעצמו: האב מעביר לו את מה שהוא צריך",
              "הילד לא מחזיר מידע ישירות; הוא מדווח על פעולה דרך callback שהאב העביר לו"),
    animation={"reveals": [{"step": 1, "show": ["bullet:0"]}, {"step": 2, "show": ["bullet:1"]}]},
    links=[back_to_map()],
    intent={"type": "know", "energy": 3, "serves": ["know:1"]},
    speakerNotes="זה הכיוון היחיד שנלמד היום: מלמעלה למטה. את הדיווח למעלה, באמצעות callback, נלמד בהמשך. כבר עכשיו כדאי לזכור שהילד לא משנה את המידע של האב.",
    citations=c7(11)))

# ------------------------------------------------------------------ setup
S.append(slide("div-setup", "s-setup", "divider", "ארבעה כלים, פקודה אחת, ויש לנו פרויקט", dark=True,
    kicker="03 · סביבת עבודה",
    bullets=B("Node.js · npm · Vite · VS Code"),
    background=photo("bg-l7-setup"),
    intent={"type": "feel", "energy": 3, "device": "first-step"},
    speakerNotes="מכאן עוברים מתכנון לקוד. החלק המעשי נבנה בהדרגה, רעיון אחד בכל פעם: סביבת עבודה, App ראשון, Component, Props.",
    citations=c7(14)))

S.append(slide("tools", "s-setup", "comparison", "Node מריץ את הכלים, Vite בונה את הפרויקט, npm מתקין ספריות",
    kicker="מה צריך להתקין",
    exhibit={"type": "table", "data": {"columns": ["כלי", "תפקיד"], "rows": [
        ["Node.js", "סביבת העבודה שמריצה את כלי הפיתוח של React, כמו npm ו-⁠Vite"],
        ["Vite", "יוצר את שלד הפרויקט ומגדיר אילו חבילות (ספריות) הפרויקט צריך"],
        ["npm", "מנהל החבילות שמגיע עם Node.js; מתקין גם את react (אין צורך להתקין בנפרד)"],
        ["VS Code", "העורך המומלץ"]]}},
    intent={"type": "know", "energy": 2},
    speakerNotes="מספיק להתקין Node.js ו-⁠VS Code. npm מגיע עם Node, ו-⁠Vite ו-⁠React מותקנים דרך npm בתוך הפרויקט.",
    citations=c7(15)))

S.append(slide("node-lts", "s-setup", "concept", "מורידים Node.js בגרסת LTS ובודקים שהיא מותקנת",
    kicker="התקנת Node.js",
    bullets=B(("LTS", "Long-Term Support: גרסה עם תמיכה ועדכוני אבטחה לאורך זמן"),
              ("Vite", "דורש Node 20.19 ומעלה, או 22.12 ומעלה"),
              "node -v   ·   npm -v", mono=(2,)),
    animation={"reveals": [{"step": 1, "show": ["bullet:0"]}, {"step": 2, "show": ["bullet:1"]}, {"step": 3, "show": ["bullet:2"]}]},
    intent={"type": "do", "energy": 3, "device": "checklist"},
    speakerNotes="לא מורידים את הגרסה העדכנית ביותר אלא את ה-⁠LTS. ההתקנה כוללת גם npm. אחרי ההתקנה פותחים טרמינל ב-⁠VS Code ומריצים את שתי הפקודות. אם שתיהן מחזירות מספר גרסה, אפשר להמשיך.",
    citations=c7(16)))

S.append(slide("create-vite", "s-setup", "concept", "פקודה אחת יוצרת פרויקט React, שלוש מריצות אותו",
    kicker="יצירת פרויקט עם Vite",
    layout="full-exhibit",
    exhibit=code(code_text="npm create vite@latest\n\ncd my-react-app\nnpm install\nnpm run dev", lang="bash", title="Terminal",
        steps=[(1, "יוצרים פרויקט. האשף שואל: Project name: my-react-app · Framework: React · Variant: JavaScript · Linter: ESLint."),
               (3, "נכנסים לתיקייה שנוצרה, לפי שם הפרויקט שבחרנו."),
               (4, "מתקינים את כל החבילות שהפרויקט צריך, כולל react. הן נשמרות בתיקייה node_modules."),
               (5, "מפעילים שרת פיתוח. הטרמינל יציג כתובת מקומית, בדרך כלל http://localhost:5173")]),
    bullets=B("ה-⁠Terminal יציג כתובת מקומית, בדרך כלל http://localhost:5173"),
    links=[{"to": "vite-folder", "label": "מה נוצר בתיקייה?", "kind": "detail"}],
    intent={"type": "do", "energy": 3, "device": "demo-to-try"},
    speakerNotes="לעבור על הפקודות בקצב של הסטודנטים. השאלות של האשף מופיעות בהערה של השורה הראשונה. את שלוש הפקודות האחרונות מריצים רק אחרי שהאשף סיים.",
    citations=c7(17)))

S.append(slide("vite-folder", "s-setup", "concept", "הפקודה יוצרת תיקייה בשם הפרויקט, עם src ו-⁠node_modules",
    kicker="להעמקה · מה עושה npm create vite@latest",
    layout="full-exhibit",
    exhibit=code(code_text="my-react-app/\n  node_modules/\n  public/\n  src/\n  .gitignore\n  eslint.config.js\n  index.html\n  package.json\n  package-lock.json\n  README.md\n  vite.config.js",
        lang="text", title="my-react-app",
        steps=[(2, "node_modules: הספריות שהותקנו ב-⁠npm install. לא עורכים ולא מעלים ל-⁠git."),
               (4, "src: כאן נמצא כל הקוד שלנו."),
               (7, "index.html: הדף היחיד של ה-⁠SPA. React מצייר בתוכו."),
               (8, "package.json: התלויות והסקריפטים, למשל npm run dev.")]),
    animation={"place": {"parent": "create-vite", "x": 0.62, "y": 0.3, "scale": 0.2, "rotate": 3}},
    links=[{"to": "create-vite", "label": "חזרה", "kind": "back"}],
    intent={"type": "know", "energy": 2},
    speakerNotes="זו רשימת הקבצים כפי שמופיעה בשקף 7-18. לא צריך להכיר את כולם. src ו-⁠package.json הם העיקר.",
    citations=c7(18)))

S.append(slide("structure", "s-setup", "concept", "ארבעה קבצים שכדאי להכיר מהיום הראשון",
    kicker="מכירים את מבנה הפרויקט",
    layout="full-exhibit",
    exhibit=code(code_text="my-react-app/\n├─ src/\n│  ├─ main.jsx\n│  ├─ App.jsx\n│  ├─ App.css\n│  └─ index.css\n├─ public/\n└─ package.json",
        lang="text", title="my-react-app",
        steps=[(3, "main.jsx: נקודת הכניסה. מחברת את React לדף."),
               (4, "App.jsx: הקומפוננטה הראשית שלנו. כאן נתחיל לכתוב."),
               (5, "App.css: עיצוב האפליקציה."),
               (8, "package.json: תלויות וסקריפטים של הפרויקט.")]),
    bullets=B("JSX הוא הרחבה של JavaScript שמאפשרת לתאר ממשק בתגיות דמויות HTML"),
    intent={"type": "know", "energy": 2, "serves": ["know:2"]},
    speakerNotes="הסיומת jsx אומרת: JavaScript עם תגיות. הדפדפן לא מבין JSX ישירות; Vite מתרגם אותו ל-⁠JavaScript רגיל.",
    citations=c7(19)))

S.append(slide("run-dev", "s-setup", "process", "npm run dev: כל שמירה בקוד מתעדכנת מיד בדפדפן",
    kicker="מריצים",
    exhibit={"type": "diagram", "data": {"kind": "steps", "style": "arrows", "items": [
        {"title": "קבצי הפרויקט"}, {"title": "Vite Dev Server", "text": "קורא ומעבד שינויים"}, {"title": "דפדפן", "text": "מציג את האפליקציה"}]}},
    bullets=B(("שגיאת אבטחה ב-⁠PowerShell?", "מריצים npm.cmd run dev")),
    animation={"build": "steps"},
    links=[back_to_map()],
    intent={"type": "do", "energy": 3, "device": "first-step"},
    speakerNotes="ב-⁠Windows חלק מהסטודנטים יקבלו שגיאה בגלל מדיניות האבטחה של PowerShell. הפתרון הפשוט: npm.cmd run dev. משאירים את הטרמינל פתוח; כל שמירה תתעדכן בדפדפן.",
    citations=c7(21)))

# ------------------------------------------------------------------ first code
S.append(slide("first-app", "s-code", "concept", "קומפוננטה היא פונקציה שמחזירה JSX",
    kicker="04 · App ראשון · src/App.jsx",
    layout="full-exhibit",
    exhibit=code(src=ST + "l7-1-first-app/src/App.jsx", title="src/App.jsx",
        steps=[(1, "export default: הקובץ מייצא את הפונקציה, כדי ש-⁠main.jsx יוכל לייבא אותה. function App: השם מתחיל באות גדולה, כך React מזהה קומפוננטה."),
               (2, "הפונקציה מחזירה JSX. הסוגריים העגולים מאפשרים לפרוס את ה-⁠JSX על כמה שורות."),
               (3, "JSX מחזיר אלמנט עוטף אחד. כאן div שמכיל את כל השאר."),
               ("4-5", "תגיות שנראות כמו HTML: כותרת ופסקה. זה מה שיופיע במסך."),
               ("6-8", "סוגרים את ה-⁠div, את הסוגריים של return ואת הפונקציה.")],
        explain={"export default": "ייצוא ברירת מחדל: מי שמייבא את הקובץ מקבל את הפונקציה הזאת.",
                 "App": "שם קומפוננטה מתחיל באות גדולה. נהוג ששם הקובץ יהיה כשם הקומפוננטה."}),
    bullets=B("מחליפים את הקוד שמגיע כברירת מחדל ב-⁠App.jsx בקוד פשוט יותר"),
    links=[{"to": "first-app-live", "label": "להריץ", "kind": "branch"}],
    intent={"type": "know", "energy": 3, "serves": ["know:2"]},
    speakerNotes="קומפוננטה פונקציונלית היא פונקציית JavaScript שמחזירה JSX. בעבר היה נהוג להגדיר קומפוננטה גם באמצעות מחלקה; היום עובדים עם פונקציות. לעבור שורה אחרי שורה עם החיצים.",
    citations=c7(20)))

S.append(slide("first-app-live", "s-code", "evidence", "בדפדפן: הכותרת והפסקה מה-⁠JSX",
    kicker="הרצה · http://localhost:5173",
    layout="split",
    exhibit=dict(react(BUN, "l7-1", hint="זו הקומפוננטה App מהשקף הקודם, רצה כאן ב-⁠React אמיתי.", height=380), side="left"),
    bullets=B("הקוד מהשקף הקודם, בלי שינוי", "כל תגית ב-⁠JSX הפכה לאלמנט בדף"),
    intent={"type": "feel", "energy": 4, "device": "surprise"},
    speakerNotes="זה לא צילום מסך: זו הקומפוננטה עצמה, רצה בתוך המצגת. אצלכם זה ייראה אותו דבר ב-⁠localhost:5173.",
    citations=c7(22)))

S.append(slide("welcome", "s-code", "concept", "קומפוננטה חדשה = קובץ חדש בתיקיית components",
    kicker="יצירת קומפוננטה · components/Welcome.jsx",
    layout="full-exhibit",
    exhibit=code(src=ST + "l7-2-component/src/components/Welcome.jsx", title="src/components/Welcome.jsx",
        steps=[(1, "הערה: איפה הקובץ נמצא. נהוג לשים קומפוננטות בתיקייה components."),
               (2, "פונקציה בשם Welcome, עם export default כדי שאפשר יהיה לייבא אותה."),
               (4, "כשה-⁠JSX הוא שורה אחת, אפשר להחזיר אותו בלי סוגריים עגולים. הקומפוננטה מחזירה כותרת h2.")]),
    intent={"type": "know", "energy": 3, "serves": ["know:2"]},
    speakerNotes="אותו מבנה כמו App: פונקציה, return, JSX. ההבדל: הקובץ נמצא בתיקייה נפרדת, ומישהו אחר ישתמש בה.",
    citations=c7(23)))

S.append(slide("export", "s-code", "concept", "export בקובץ של הקומפוננטה מאפשר להשתמש בה בקובץ אחר",
    kicker="import/export · מייצאים",
    layout="full-exhibit",
    exhibit=code(src=ST + "l7-3-import-export/src/components/Welcome.jsx", title="components/Welcome.jsx",
        steps=[(1, "export default: הקובץ \"מוציא החוצה\" את Welcome. בלי השורה הזאת אי אפשר לייבא אותה.")],
        explain={"export default": "לכל קובץ יש לכל היותר ייצוא ברירת מחדל אחד."}),
    bullets=B("קומפוננטה יכולה להיות בקובץ נפרד, ואז מייבאים אותה לקובץ שבו משתמשים בה"),
    intent={"type": "know", "energy": 2, "serves": ["know:2"]},
    speakerNotes="שני השקפים האלה הם שני הצדדים של אותו חיבור: כאן מייצאים, בשקף הבא מייבאים.",
    citations=c7(24)))

S.append(slide("import", "s-code", "concept", "import בקובץ שמשתמש בקומפוננטה, ואז היא תגית",
    kicker="import/export · מייבאים",
    layout="full-exhibit",
    exhibit=code(src=ST + "l7-3-import-export/src/App.jsx", title="App.jsx",
        steps=[(1, "import: מביאים את Welcome מהקובץ. הנתיב יחסי לקובץ הנוכחי, ואפשר לוותר על הסיומת .jsx."),
               (3, "משתמשים בקומפוננטה כמו בתגית: <Welcome />.")],
        explain={"./components/Welcome": "נתיב יחסי: מהתיקייה של App.jsx אל components/Welcome.jsx."}),
    links=[{"to": "app-welcome", "label": "הדוגמה המלאה", "kind": "branch"}],
    intent={"type": "know", "energy": 2, "serves": ["know:2"]},
    speakerNotes="שם המשתנה ב-⁠import הוא השם שבו נשתמש בתגית. בגלל שזה ייצוא ברירת מחדל, אפשר היה לבחור שם אחר, אבל נהוג לשמור על אותו שם.",
    citations=c7(24)))

S.append(slide("app-welcome", "s-code", "concept", "App מייבא את Welcome ומציב אותו מתחת לכותרת",
    kicker="שימוש בקומפוננטה · App.jsx",
    layout="full-exhibit",
    exhibit=code(src=ST + "l7-2-component/src/App.jsx", title="src/App.jsx",
        steps=[(2, "מייבאים את Welcome מתיקיית components."),
               (6, "הכותרת של App נשארת כמו קודם."),
               (7, "כאן React מריץ את Welcome ומציב את מה שהיא מחזירה: <h2>Welcome to React!</h2>.")],
        explain={"<Welcome />": "<Welcome /> זהה ל-<Welcome></Welcome>: תגית שנסגרת בעצמה."}),
    intent={"type": "know", "energy": 3, "serves": ["know:2"]},
    speakerNotes="זו הנקודה שבה עץ הקומפוננטות הופך לקוד: App הוא האב, Welcome הוא הילד.",
    citations=c7(25)))

S.append(slide("app-welcome-live", "s-code", "evidence", "App מציג את הכותרת שלו ואת מה ש-⁠Welcome מחזירה",
    kicker="הרצה",
    layout="split",
    exhibit=dict(react(BUN, "l7-2", hint="הקוד של App.jsx ו-⁠Welcome.jsx מהשקפים הקודמים.", height=380), side="left"),
    bullets=B("<Welcome /> = <Welcome></Welcome>", "App הוא האב, Welcome הוא הילד", mono=(0,)),
    intent={"type": "feel", "energy": 4, "device": "surprise"},
    speakerNotes="בשקף 7-26 בהרצאה מופיעה גם השורה Hello React!. בקוד של שקף 7-25 אין את השורה הזאת, ולכן כאן היא לא מופיעה: זה בדיוק מה שהקוד מייצר.",
    citations=c7(26)))

S.append(slide("file-org", "s-code", "concept", "מפרידים קומפוננטות, עיצוב ונקודת כניסה",
    kicker="ארגון קבצים בפרויקט",
    layout="full-exhibit",
    exhibit=code(code_text="src/\n├── components/\n│   ├── ProductPage.jsx\n│   ├── ProductInfo.jsx\n│   └── ProductDetails.jsx\n├── styles/\n│   ├── App.css\n│   └── ProductPage.css\n├── App.jsx\n├── main.jsx\n└── index.css",
        lang="text", title="מבנה תיקיות מומלץ",
        steps=[("2-5", "components: קובצי הקומפוננטות של הממשק."),
               ("6-8", "styles: קובצי CSS לעיצוב הקומפוננטות."),
               (9, "App.jsx: הקומפוננטה הראשית, ישירות תחת src."),
               (10, "main.jsx: נקודת הכניסה לאפליקציה.")]),
    bullets=B("עץ התיקיות אינו עץ הקומפוננטות; React אינו מחייב מבנה תיקיות מסוים"),
    links=[back_to_map()],
    intent={"type": "know", "energy": 2},
    speakerNotes="חשוב: התיקיות הן ארגון של קבצים. היחסים בין הקומפוננטות נקבעים לפי מי מייבא ומציב את מי, לא לפי התיקייה.",
    citations=c7(27)))

# ------------------------------------------------------------------ props
S.append(slide("div-props", "s-props", "divider", "Props: המידע זורם במורד העץ, מהאב לילד", dark=True,
    kicker="05 · Props",
    bullets=B("אותה קומפוננטה, מידע אחר בכל פעם"),
    background=photo("bg-l7-props"),
    intent={"type": "feel", "energy": 4, "device": "vision"},
    speakerNotes="עד עכשיו Welcome הציגה תמיד אותו טקסט. איך נגרום לה להגיד שלום לכל אחד בשמו?",
    citations=c7(28)))

S.append(slide("props-child", "s-props", "concept", "הילד מקבל name ומציג אותו בתוך סוגריים מסולסלים",
    kicker="props · הילד · components/Welcome.jsx",
    layout="full-exhibit",
    exhibit=code(src=ST + "l7-4-props/src/components/Welcome.jsx", title="src/components/Welcome.jsx",
        steps=[(1, "Child: זו קומפוננטת הילד."),
               (2, "({name}): הקומפוננטה מקבלת את ה-⁠props, ושולפת מהם את name."),
               (4, "{name} בתוך JSX: כאן יופיע הערך שהאב העביר. סוגריים מסולסלים = ביטוי JavaScript.")],
        explain={"{name}": "סוגריים מסולסלים בתוך JSX מכניסים ערך של JavaScript לתוך התגית."}),
    intent={"type": "know", "energy": 3, "serves": ["know:1"]},
    speakerNotes="שימו לב לשני המקומות של {name}: בפרמטרים של הפונקציה זה שליפה מאובייקט ה-⁠props, ובתוך ה-⁠h2 זה הצגת הערך. בהרצאה הבאה נראה את זה בפירוט.",
    citations=c7(28)))

S.append(slide("props-father", "s-props", "concept", "האב מעביר name כמו מאפיין של תגית",
    kicker="props · האב · App.jsx",
    layout="full-exhibit",
    exhibit=code(src=ST + "l7-4-props/src/App.jsx", title="src/App.jsx",
        steps=[(1, "Father: זו קומפוננטת האב."),
               (8, "name=\"Dana\": מעבירים לילד prop בשם name עם הערך Dana."),
               ("9-10", "אותה קומפוננטה, ערכים אחרים: Noa ו-⁠Yosi. זה השימוש החוזר.")],
        explain={"name=\"Dana\"": "זה נראה כמו מאפיין של HTML, אבל זה prop: מידע שהאב מעביר לילד."}),
    bullets=B("שורות 8-10 הן הקוד מהשקף; השאר משלים את הקובץ"),
    links=[{"to": "props-object", "label": "איך React מעביר כמה props?", "kind": "detail"}],
    intent={"type": "know", "energy": 3, "serves": ["know:1"]},
    speakerNotes="בשקף המקורי מופיעות רק שלוש השורות של Welcome, עם שלוש נקודות במקום שאר הקובץ. כאן הקובץ המלא, כדי שאפשר יהיה להריץ אותו.",
    citations=c7(28)))

S.append(slide("props-object", "s-props", "concept", "כמה props מגיעים לילד כאובייקט אחד",
    kicker="להעמקה · כיצד React מעביר מספר props",
    layout="full-exhibit",
    exhibit=code(code_text="<ProductGallery image={product.image} name={product.name} />", lang="jsx", title="קומפוננטת האב: העברת שתי תכונות",
        steps=[(1, "React מאגד את שתי התכונות לאובייקט props אחד: { image: \"/shirt.svg\", name: \"Classic T-Shirt\" }. שם כל prop הופך למפתח באובייקט."),
               (1, "בילד: function ProductGallery(props), ואז props.image ו-⁠props.name. הילד מקבל פרמטר אחד מסוג אובייקט, ולא שני פרמטרים נפרדים.")]),
    bullets=B("{ image: \"/shirt.svg\", name: \"Classic T-Shirt\" }", mono=(0,)),
    animation={"place": {"parent": "props-father", "x": 0.62, "y": 0.3, "scale": 0.2, "rotate": 3}},
    links=[{"to": "props-father", "label": "חזרה", "kind": "back"}],
    intent={"type": "know", "energy": 2},
    speakerNotes="זה מסביר למה בילד כתבנו ({name}) עם סוגריים מסולסלים: שולפים מפתח מתוך אובייקט ה-⁠props.",
    citations=c7(32)))

S.append(slide("props-live", "s-props", "evidence", "קומפוננטה אחת, שלושה שמות, שלוש כותרות",
    kicker="הרצה",
    layout="split",
    exhibit=dict(react(BUN, "l7-4", hint="App מעביר name שונה לכל Welcome.", height=520), side="left"),
    bullets=B("Welcome נכתבה פעם אחת", "האב קובע מה היא מציגה"),
    intent={"type": "feel", "energy": 4, "device": "surprise"},
    speakerNotes="בשקף 7-29 כתוב Welcome Dana!, אבל הקוד בשקף 7-28 מחזיר Welcome to {name}!. מה שרואים כאן הוא הפלט האמיתי של הקוד. זו הזדמנות לשאול את הכיתה: מה צריך לשנות כדי לקבל Welcome Dana!?",
    citations=c7(29)))

S.append(slide("quiz-props", "s-props", "concept", "מה יוצג במסך?",
    kicker="בדיקה קצרה",
    engagement=quiz("עם Welcome מהשקף הקודם, מה יציג <Welcome name=\"Noa\"/>?",
        [("a", "Welcome to Noa!"), ("b", "Welcome to {name}!"), ("c", "Welcome to name!"), ("d", "שגיאה: name לא הוגדר")],
        "a",
        "נכון: {name} מוחלף בערך שהאב העביר, Noa.",
        "בתוך JSX, הסוגריים המסולסלים מחשבים ביטוי. name הוא prop שהאב העביר, והערך שלו הוא Noa.",
        cue="לשאול גם: מה יקרה אם נשכח את הסוגריים המסולסלים? (יוצג המילה name)"),
    intent={"type": "do", "energy": 4, "device": "choice"},
    speakerNotes="אם יש בלבול בין {name} לבין name, לחזור לשקף של הילד.",
    links=[{"to": "props-child", "label": "חזרה לקוד הילד", "kind": "back"}],
    citations=c7(28)))

S.append(slide("shopco-flow", "s-props", "evidence", "בעץ של ShopCo רואים בדיוק מה כל ילד מקבל",
    kicker="דוגמת קוד למסך מוצר בחנות · זרימת מידע",
    layout="full-exhibit",
    exhibit={"type": "image", "ref": "tree-shopco-props",
             "caption": "נתוני המוצר מוגדרים ב-⁠ProductPage · הטקסט של הכפתור מוגדר ב-⁠ProductInfo"},
    intent={"type": "know", "energy": 3, "serves": ["know:1"]},
    speakerNotes="החצים מראים קשר אב-ילד, והטקסט על כל חץ הוא ה-⁠props שעוברים. App לא מעביר כלום. ProductGallery מקבלת רק תמונה ושם. SizeSelector לא מקבלת props בכלל.",
    citations=c7(31)))

S.append(slide("where-data", "s-props", "concept", "מגדירים מידע במקום הקרוב ביותר לכל מי שצריך אותו",
    kicker="איפה נכון להגדיר את נתוני המוצר?",
    exhibit={"type": "diagram", "data": {"kind": "hub", "center": "ProductPage", "items": [
        {"title": "ProductInfo", "text": "מקבלת את אובייקט המוצר"},
        {"title": "ProductGallery", "text": "רק שם ותמונה"},
        {"title": "App", "text": "לא צריכה את נתוני המוצר"}]}},
    bullets=B("ProductPage מחזיקה: שם · מחיר · קטגוריה · מלאי · תיאור · תמונה",
              "מקור נתונים אחד, בלי שכפול; אין צורך להעלות את נתוני המוצר ל-⁠App"),
    animation={"reveals": [{"step": 1, "show": ["bullet:0"]}, {"step": 2, "show": ["bullet:1"]}]},
    intent={"type": "know", "energy": 3, "serves": ["know:1"]},
    speakerNotes="השאלה היא: מי האב הקרוב ביותר לכל מי שצריך את המידע? ProductInfo ו-⁠ProductGallery צריכות את המוצר, והאב המשותף שלהן הוא ProductPage.",
    citations=c7(33)))

S.append(slide("button-text", "s-props", "concept", "טקסט הכפתור מוגדר למטה, ב-⁠ProductInfo",
    kicker="לא כל מידע צריך להיות בראש העץ",
    exhibit={"type": "diagram", "data": {"kind": "steps", "style": "cards", "items": [
        {"title": "אחריות מקומית", "text": "ProductInfo מרכיבה את אזור הפעולות וקובעת איזה טקסט להציג בכפתור"},
        {"title": "צימוד נמוך", "text": "App ו-⁠ProductPage אינן צריכות להכיר את הטקסט או להעביר אותו הלאה"},
        {"title": "שימוש חוזר", "text": "הכפתור מקבל טקסט מבחוץ, ולכן אפשר להציג אותו עם כיתוב אחר"}]}},
    bullets=B("אפשר היה להגדיר טקסט קבוע בכפתור עצמו, אם אין צורך בגמישות או בשימוש חוזר"),
    animation={"build": "steps"},
    intent={"type": "know", "energy": 3, "serves": ["know:1"]},
    speakerNotes="text: Add to cart עובר מ-⁠ProductInfo ל-⁠AddToCartButton. זו החלטת תכנון, לא חוק: אם הכפתור תמיד אומר אותו דבר, אפשר לקבע את הטקסט בתוכו.",
    citations=c7(34)))

S.append(slide("local-vs-props", "s-props", "comparison", "ההחלטה מה מקומי ומה עובר ב-⁠props תלויה באחריות",
    kicker="מה נשאר מקומי ומה מועבר כ-⁠props?",
    exhibit={"type": "table", "data": {"columns": ["מידע", "מיקום / יעד", "היגיון"], "rows": [
        ["נתוני מוצר", "ProductPage", "משמשים יותר מקומפוננטה אחת"],
        ["שם ותמונה", "ProductGallery מקבלת", "רק המידע הנדרש לתצוגה"],
        ["טקסט הכפתור", "ProductInfo מגדירה", "האב הישיר קובע את הכיתוב"],
        ["מידות S, M, L, XL", "SizeSelector מגדירה", "בדוגמה הן קבועות ומקומיות"]]}},
    bullets=B("אם המידות יהיו שונות לכל מוצר, נכון יהיה לשלב אותן בנתוני המוצר ולהעביר אותן לילד"),
    intent={"type": "know", "energy": 2, "serves": ["know:1"]},
    speakerNotes="השורה האחרונה מעניינת: היום המידות קבועות, ולכן הן מקומיות. ברגע שהן תלויות במוצר, הן עוברות להיות חלק מנתוני המוצר ויורדות כ-⁠props.",
    citations=c7(35)))

S.append(slide("quiz-where", "s-props", "concept", "המידות משתנות ממוצר למוצר. איפה מגדירים אותן?",
    kicker="בדיקה קצרה",
    engagement=quiz("נניח שלכל מוצר יש מידות אחרות. איפה נכון להגדיר את רשימת המידות?",
        [("a", "ב-⁠SizeSelector, כרשימה קבועה"), ("b", "בנתוני המוצר ב-⁠ProductPage, ולהעביר כ-⁠props"),
         ("c", "ב-⁠App, כדי שכולם יוכלו לגשת"), ("d", "בקובץ CSS")],
        "b",
        "נכון: המידות הפכו לחלק מהמוצר. הן נשמרות עם שאר נתוני המוצר ויורדות במורד העץ.",
        "כדאי לשאול: מי האב הקרוב ביותר שמחזיק את המידע שתלוי במוצר?"),
    links=[back_to_map()],
    intent={"type": "do", "energy": 4, "device": "choice"},
    speakerNotes="זו בדיוק ההערה מתחתית השקף הקודם, כשאלה.",
    citations=c7(35)))

# ------------------------------------------------------------------ wrap
S.append(slide("summary", "s-wrap", "concept", "מתכננים ממשק כעץ של קומפוננטות, לא כמסך אחד גדול",
    kicker="סיכום השיעור",
    exhibit={"type": "diagram", "data": {"kind": "steps", "style": "cards", "items": [
        {"title": "Component", "text": "יחידת ממשק עם אחריות ברורה"},
        {"title": "Props", "text": "מידע שמתקבל מהקומפוננטה האב"},
        {"title": "Event · בהמשך", "text": "פעולה של המשתמש שמפעילה פונקציה"},
        {"title": "State · בהמשך", "text": "מידע שהקומפוננטה זוכרת"}]}},
    bullets=B("רעיון מרכזי לקראת ההמשך: שינוי במצב גורם לחישוב תצוגה מחדש ולעדכון המסך"),
    animation={"build": "steps"},
    intent={"type": "feel", "energy": 4, "device": "vision", "serves": ["know:0", "know:1", "know:2", "feel"]},
    speakerNotes="שני הראשונים למדנו היום. שני האחרונים הם ההרצאה הבאה. הערך המוסף: להבין איך מפרקים, מתכננים ומחברים ממשק לפני כתיבת הקוד.",
    citations=c7(30)))

S.append(slide("principles", "s-wrap", "process", "ארבע שאלות לפני כל קומפוננטה",
    kicker="עקרונות תכנון לפני כתיבת קוד",
    exhibit={"type": "diagram", "data": {"kind": "steps", "style": "numbered", "items": [
        {"title": "אחריות", "text": "מה תפקיד הקומפוננטה?"},
        {"title": "צריכת מידע", "text": "איזה מידע היא באמת צריכה?"},
        {"title": "מיקום המידע", "text": "מי האב הקרוב ביותר לכל מי שזקוק למידע?"},
        {"title": "ממשק", "text": "מה מועבר ב-⁠props ומה נשאר מקומי?"}]}},
    bullets=B("בפרויקט הנוכחי מידע יורד מהאב לילד בלבד; State ואירועים יילמדו בהמשך"),
    animation={"build": "steps"},
    links=[{"to": "arch-example", "label": "דוגמת ארכיטקטורה מלאה", "kind": "detail"}],
    intent={"type": "do", "energy": 3, "device": "checklist"},
    speakerNotes="אלה השאלות לשאול בכל פעם שמוסיפים קומפוננטה לפרויקט. אפשר להדפיס אותן ולהשאיר ליד המחשב.",
    citations=c7(36)))

S.append(slide("arch-example", "s-wrap", "evidence", "מפונקציות המערכת לארכיטקטורת צד הלקוח",
    kicker="להעמקה · Architecture Design Steps",
    layout="full-exhibit",
    exhibit={"type": "image", "ref": "tree-client-architecture",
             "caption": "Use cases (Login, Register, View Catalog, Checkout…) → פונקציות בצד הלקוח → עץ קומפוננטות. תודה לד\"ר נעמי אונקולוס-שפיגל, מכללת בראודה"},
    animation={"place": {"parent": "principles", "x": 0.62, "y": 0.3, "scale": 0.2, "rotate": 3}},
    links=[{"to": "principles", "label": "חזרה", "kind": "back"}],
    intent={"type": "know", "energy": 2},
    speakerNotes="בדוגמה מתחילים ממקרי השימוש: Login, Logout, Register, Manage Profile, View Catalog, Checkout. לכל אחד מפרטים פונקציות בצד הלקוח ובצד השרת, ומהן גוזרים את העץ: ניהול ממשק, ניהול רכישה וניהול משתמשים.",
    citations=c7("37-39")))

S.append(slide("close", "s-wrap", "close", "עד השיעור הבא: פרויקט Vite ו-⁠Welcome שמקבלת name", dark=True,
    kicker="מה עושים עכשיו",
    bullets=B("npm create vite@latest → npm install → npm run dev",
              "יוצרים components/Welcome.jsx ומעבירים לה שלושה שמות מ-⁠App",
              "מציירים עץ קומפוננטות לדף אחד באתר שאתם אוהבים"),
    background=photo("bg-l7-close"),
    animation={"reveals": [{"step": 1, "show": ["bullet:0"]}, {"step": 2, "show": ["bullet:1"]}, {"step": 3, "show": ["bullet:2"]}]},
    intent={"type": "do", "energy": 4, "device": "first-step", "serves": ["do"]},
    speakerNotes="הצעד הראשון אפשר לעשות כבר היום: להתקין Node LTS ולהריץ npm create vite@latest. בהרצאה הבאה נוסיף לקומפוננטות אירועים ומצב.",
    citations=c7(30)))

secs = sections_from(S, [
    ("s-start", "פתיחה", None),
    ("s-why", "למה React", "ספרייה · SPA · שלוש שכבות"),
    ("s-think", "חשיבה בקומפוננטות", "ממסך לעץ רכיבים"),
    ("s-setup", "סביבת עבודה", "Node · Vite · npm"),
    ("s-code", "קוד ראשון", "App · Welcome · import/export"),
    ("s-props", "Props", "מידע יורד מהאב לילד"),
    ("s-wrap", "סיכום ותכנון", "ארבע שאלות לפני קוד"),
])

photos = ["bg-l7-cover", "bg-l7-why", "bg-l7-think", "bg-l7-setup", "bg-l7-props", "bg-l7-close"]
usage = {"bg-l7-cover": ["cover"], "bg-l7-why": ["div-why"], "bg-l7-think": ["div-think"], "bg-l7-setup": ["div-setup"],
         "bg-l7-props": ["div-props"], "bg-l7-close": ["close"]}
assets = assets_for(photos, usage) + [
    {"id": "tree-product-page", "path": "assets/tree-product-page.svg", "kind": "diagram", "provider": "original",
     "credit": "", "alt": "עץ קומפוננטות: ProductPage מכילה את ProductInfo ואת ProductGallery; ProductInfo מכילה את ProductDetails, SizeSelector ו-⁠AddToCartButton", "usedIn": ["product-tree"]},
    {"id": "tree-shopco-props", "path": "assets/tree-shopco-props.svg", "kind": "diagram", "provider": "original",
     "credit": "", "alt": "App מעל ProductPage; ProductPage מעבירה product ל-⁠ProductInfo ו-⁠image, name ל-⁠ProductGallery; ProductInfo מעבירה product ל-⁠ProductDetails ו-⁠text ל-⁠AddToCartButton", "usedIn": ["shopco-flow"]},
    {"id": "flow-parent-child", "path": "assets/flow-parent-child.svg", "kind": "diagram", "provider": "original",
     "credit": "", "alt": "ProductPage מחזיקה את נתוני המוצר ומעבירה props: product אל ProductInfo", "usedIn": ["parent-child"]},
    {"id": "tree-client-architecture", "path": "assets/tree-client-architecture.svg", "kind": "diagram", "provider": "original",
     "credit": "", "alt": "APP מתפצל ל-⁠GUI management, Purchase management ו-⁠User management, ולכל אחד קומפוננטות משלו", "usedIn": ["arch-example"]},
]

bp = {
    "meta": {"title": "הרצאה 7: מבוא ל-⁠React וחשיבה בקומפוננטות", "subtitle": "ממסך לעץ קומפוננטות · סביבת עבודה · Component · Props",
             "authors": ["מבוסס על הרצאה 7 של ד\"ר אורלי ברזילי, תכנות WEB"], "event": "תכנות WEB",
             "date": "2026-12-09", "language": "he", "rtl": True, "aspect": "16:9", "durationMinutes": 90,
             "audience": {"who": "סטודנטים לתואר בקורס תכנות WEB", "expertise": "informed", "goal": "learn",
                          "profile": "סטודנטים שלמדו HTML, CSS ו-⁠JavaScript ופוגשים React בפעם הראשונה",
                          "priorKnowledge": "HTML, CSS, JavaScript (פונקציות, אובייקטים, מודולים), מבוא ל-⁠OOD",
                          "motivation": "לבנות ממשק אמיתי לפרויקט הקורס"},
             "deliveryMode": "live-talk", "tone": "ברור, מעשי, צעד אחרי צעד",
             "accessibility": {"reducedMotion": False}},
    "narrative": {"scaffold": "workshop",
                  "throughline": "ממשק React מתכננים כעץ של קומפוננטות, כל אחת עם אחריות אחת, ומעבירים מידע מהאב לילד ב-⁠props.",
                  "ask": "להקים פרויקט Vite ולכתוב קומפוננטה שמקבלת props.",
                  "objectives": {"know": ["איך מפרקים מסך לעץ קומפוננטות לפי אחריות",
                                          "איך props מעבירים מידע מהאב לילד, ואיפה נכון להגדיר מידע",
                                          "קומפוננטה היא פונקציה שמחזירה JSX, ומחברים אותה ב-⁠import/export"],
                                 "feel": {"from": "React נראה כמו עוד שפה חדשה", "to": "React הוא דרך מסודרת לחשוב על ממשק שאני כבר מכיר"},
                                 "do": {"action": "להקים פרויקט Vite ולכתוב Welcome שמקבלת name", "when": "עד השיעור הבא",
                                        "firstStep": "להתקין Node LTS ולהריץ npm create vite@latest"}}},
    "design": design(),
    "sources": [
        {"id": "lec7", "title": "הרצאה 7: מבוא לריאקט וחשיבה בקומפוננטות", "shortTitle": "הרצאה 7",
         "kind": "pdf", "creator": "ד\"ר אורלי ברזילי", "file": {"name": "הרצאה_7-_מבוא_לריאקט_וחשיבה_בקומפוננטות.pdf"},
         "accessedAt": "2026-12-09", "notes": "שקפים 37-39: דוגמה של ד\"ר נעמי אונקולוס-שפיגל, מכללת בראודה"}],
    "sections": secs,
    "slides": S,
    "navigation": {"mode": "canvas", "hubSlideId": "map", "startSlideId": "cover",
                   "canvas": {"layout": "auto", "depth": False, "spacing": 0.35}},
    "assets": assets,
}
write(bp, os.path.join(ROOT, "lecture7-he.blueprint.json"))
