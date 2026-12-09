# -*- coding: utf-8 -*-
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bp_common import *  # noqa

BUN = "code/bundles/lecture8.js"
ST = "code/stages/"
SN = "code/snippets/"


def c8(n):
    return [{"sourceId": "lec8", "locator": "שקף %s" % n}]


S = []
# ------------------------------------------------------------------ start
S.append(slide("cover", "s-start", "cover", "הרצאה 8: Props, Events ו-State", dark=True,
    kicker="תכנות WEB",
    bullets=B("קומפוננטה שמקבלת מידע, מגיבה ללחיצה, זוכרת ומציירת מחדש"),
    background=photo("bg-l8-cover"),
    animation={"background": "kenburns"},
    intent={"type": "feel", "energy": 4, "device": "vision"},
    speakerNotes="בהרצאה הקודמת הקומפוננטות שלנו רק הציגו. היום הן יתחילו להגיב: המשתמש לוחץ, הקומפוננטה זוכרת, והמסך משתנה. בסוף השיעור יהיה לכם מונה שעובד בשתי דרכים.",
    citations=c8(2)))

S.append(slide("recap", "s-start", "concept", "מה כבר מכירים מההרצאה הקודמת",
    kicker="חזרה קצרה",
    exhibit={"type": "diagram", "data": {"kind": "steps", "style": "cards", "items": [
        {"title": "Component", "text": "יחידת ממשק עם אחריות ברורה"},
        {"title": "Component Tree", "text": "מבנה היררכי של קומפוננטות"},
        {"title": "Parent / Child", "text": "קשר בין קומפוננטת אב וילד"},
        {"title": "Props", "text": "מידע שהאב מעביר לילד"}]}},
    bullets=B("עד עכשיו מידע עבר רק מהאב לילד"),
    animation={"build": "steps", "transition": "fade"},
    intent={"type": "know", "energy": 2, "serves": ["know:0"]},
    speakerNotes="ארבעה מושגים מההרצאה הקודמת. אם אחד מהם לא ברור, זה הזמן לשאול: כל מה שנבנה היום יושב עליהם.",
    citations=c8(3)))

S.append(slide("bridge", "s-start", "concept", "המשתמש לוחץ על כפתור. מה קורה עכשיו?",
    kicker="שאלת פתיחה",
    engagement=quiz("כפתור Add ליד מונה שמציג 0. המשתמש לוחץ. מה צריך לקרות כדי שיופיע 1?",
        [("a", "לשנות את ה-HTML ידנית עם getElementById"), ("b", "לטעון את הדף מחדש"),
         ("c", "לזכור את המספר החדש ולצייר את הקומפוננטה מחדש"), ("d", "האב צריך להעביר prop חדש")],
        "c",
        "בדיוק השרשרת של היום: אירוע, פונקציה, עדכון מצב, ציור מחדש.",
        "ב-React לא נוגעים ב-DOM ידנית ולא טוענים דף. הקומפוננטה זוכרת ערך, ו-React מצייר אותה מחדש כשהוא משתנה.",
        cue="לאסוף תשובות בהצבעה, לא לחשוף. נחזור לשאלה הזאת בשקף של המונה."),
    links=[{"to": "state-cycle", "label": "ישר לשרשרת", "kind": "branch"}],
    intent={"type": "feel", "energy": 4, "device": "question"},
    speakerNotes="מי שבחר getElementById חושב כמו ב-JavaScript של השבוע שעבר, וזה טבעי. היום נראה למה ב-React עושים את זה אחרת.",
    citations=c8(3)))

S.append(slide("map", "s-start", "agenda", "ארבע תחנות. בחרו מאיפה להתחיל",
    kicker="מפת השיעור",
    intent={"type": "do", "energy": 3, "device": "choice"},
    speakerNotes="בכיתה נעבור לפי הסדר. בחזרה על החומר אפשר לקפוץ לכל תחנה; מקש M מחזיר לכאן מכל מקום.",
    citations=c8(2)))

# ------------------------------------------------------------------ props
S.append(slide("div-props", "s-props", "divider", "Props: הילד לא מחפש מידע, האב נותן לו", dark=True,
    kicker="01 · Props",
    bullets=B("Parent מחזיק את הנתונים · props · Child מציג אותם"),
    background=photo("bg-l8-props"),
    intent={"type": "feel", "energy": 3, "device": "contrast"},
    speakerNotes="כלל ראשון: הילד לא הולך לחפש מידע לבד. האב נותן לו את מה שהוא צריך, דרך props.",
    citations=c8(4)))

S.append(slide("props-parent", "s-props", "concept", "האב מעביר name כמחרוזת ו-price בסוגריים מסולסלים",
    kicker="Props · הקוד באבא · App.jsx",
    layout="full-exhibit",
    exhibit=code(src=ST + "l8-1-props/src/App.jsx", title="src/App.jsx",
        steps=[(1, "מייבאים את ProductCard מתיקיית components."),
               ("6-9", "משתמשים ב-ProductCard כמו בתגית, ומעבירים לה שני props."),
               (7, "name=\"Laptop\": מחרוזת נכתבת במירכאות, כמו מאפיין של HTML."),
               (8, "price={2500}: מספר, משתנה או ביטוי נכתבים בסוגריים מסולסלים, כדי שלא ייחשבו מחרוזת.")],
        explain={"{2500}": "בלי הסוגריים, \"2500\" היה מגיע כמחרוזת ולא כמספר."}),
    intent={"type": "know", "energy": 3, "serves": ["know:0"]},
    speakerNotes="ההבדל בין המירכאות לסוגריים המסולסלים קטן בעין וגדול בתוצאה: price=\"2500\" הוא טקסט, price={2500} הוא מספר שאפשר לחשב איתו.",
    citations=c8(5)))

S.append(slide("props-child", "s-props", "concept", "הילד שולף name ו-price ומציג אותם ב-JSX",
    kicker="Props · הקוד בילד · ProductCard.jsx",
    layout="full-exhibit",
    exhibit=code(src=ST + "l8-1-props/src/components/ProductCard.jsx", title="src/components/ProductCard.jsx",
        steps=[(1, "({ name, price }): הילד מקבל את ה-props ושולף מהם שני ערכים."),
               (4, "{name} בתוך h2: מציגים ערך של משתנה בתוך JSX בסוגריים מסולסלים."),
               (5, "Price: {price}: טקסט קבוע וערך משתנה באותה שורה.")],
        explain={"{ name, price }": "פירוק אובייקט (destructuring): שני משתנים מתוך אובייקט ה-props."}),
    intent={"type": "know", "energy": 3, "serves": ["know:0"]},
    speakerNotes="שימו לב שהשמות בילד זהים לשמות שהאב כתב: name ו-price. ככה React יודע מה לשים איפה.",
    citations=c8(6)))

S.append(slide("props-live", "s-props", "evidence", "Laptop ו-2500 עברו מהאב והופיעו אצל הילד",
    kicker="הרצה",
    layout="split",
    exhibit=dict(react(BUN, "l8-1", hint="App מעביר name ו-price ל-ProductCard.", height=420), side="left"),
    bullets=B("App לא מציג כלום בעצמו", "ProductCard מציגה מה שקיבלה"),
    intent={"type": "feel", "energy": 3, "device": "surprise"},
    speakerNotes="זו ההרצה האמיתית של שני הקבצים מהשקפים הקודמים. נסו לשנות את המחיר ב-App ולראות שהכרטיס משתנה.",
    citations=c8(5)))

S.append(slide("props-ways", "s-props", "concept", "הילד מקבל אובייקט אחד: מפרקים אותו או ניגשים דרכו",
    kicker="Props · שתי דרכים לקבלת נתונים בילד",
    layout="full-exhibit",
    exhibit=code(code_text="function ProductCard({ name, price }) {\n  // name, price\n}\n\nfunction ProductCard(props) {\n  // props.name\n  // props.price\n}",
        lang="jsx", check="statements", title="שתי דרכים, אותה תוצאה",
        steps=[("1-3", "פירוק האובייקט (Destructuring): שני משתנים, name ו-price."),
               ("5-8", "קבלת האובייקט כולו: ניגשים לתכונות דרך props.name ו-props.price.")]),
    bullets=B("<ProductCard name=\"Laptop\" price={2500} /> → {name: \"Laptop\", price: 2500}", mono=(0,)),
    links=[{"to": "props-wrong", "label": "ומה לא עובד?", "kind": "detail"}],
    intent={"type": "know", "energy": 3, "serves": ["know:0"]},
    speakerNotes="האב העביר שתי תכונות, אבל הילד מקבל פרמטר אחד: אובייקט. שתי הדרכים נכונות; בקורס נעדיף את הפירוק כי הוא קצר וקריא.",
    citations=c8(7)))

S.append(slide("props-wrong", "s-props", "concept", "לא נכון: שני פרמטרים נפרדים",
    kicker="להעמקה · טעות נפוצה",
    layout="full-exhibit",
    exhibit=code(code_text="function ProductCard(name, price)", lang="jsx", check="none", title="לא נכון",
        mark={"warn": "1"},
        steps=[(1, "React מעביר לקומפוננטה פרמטר אחד: אובייקט ה-props. כאן name יקבל את האובייקט כולו, ו-price יהיה undefined.")]),
    animation={"place": {"parent": "props-ways", "x": 0.62, "y": 0.3, "scale": 0.2, "rotate": 3}},
    links=[{"to": "props-ways", "label": "חזרה", "kind": "back"}],
    intent={"type": "know", "energy": 2},
    speakerNotes="זו הטעות הכי נפוצה בשבוע הראשון. אם על המסך מופיע [object Object] במקום שם, כנראה שזו הסיבה.",
    citations=c8(7)))

S.append(slide("quiz-props", "s-props", "concept", "מה מגיע מבחוץ, ומה קבוע?",
    kicker="בדיקה קצרה",
    engagement=quiz("ProductCard מציגה מוצר אחד: שם (Laptop), מחיר (2500), קטגוריה (Computers). מה מהם צריך להיות props?",
        [("a", "רק השם"), ("b", "שם, מחיר וקטגוריה"), ("c", "אף אחד: כותבים אותם בתוך ProductCard"), ("d", "רק המחיר, כי הוא מספר")],
        "b",
        "נכון: שלושתם משתנים בין מוצר למוצר. מידע קבוע, כמו המילה Price, בדרך כלל לא יהיה props.",
        "כלל האצבע: נתון שמשתנה בין מופעים שונים של אותה קומפוננטה הוא מועמד טוב ל-props.",
        cue="לשאול בהמשך: והמילה 'Price:'? (קבועה, לא props)"),
    intent={"type": "do", "energy": 4, "device": "choice"},
    speakerNotes="לחשוב על שני כרטיסי מוצר זה ליד זה: מה שונה ביניהם הוא props, מה שזהה נשאר בתוך הקומפוננטה.",
    links=[back_to_map()],
    citations=c8(8)))

# ------------------------------------------------------------------ events
S.append(slide("div-events", "s-events", "divider", "Events: המשתמש עושה משהו, ופונקציה רצה", dark=True,
    kicker="02 · Events",
    bullets=B("לחיצה, הקלדה, שליחת טופס ועוד"),
    background=photo("bg-l8-events"),
    intent={"type": "feel", "energy": 3, "device": "contrast"},
    speakerNotes="Event הוא משהו שקורה בממשק. עד עכשיו הקומפוננטות רק הציגו; עכשיו הן מגיבות.",
    citations=c8(9)))

S.append(slide("event-chain", "s-events", "concept", "לחיצה → onClick → הפונקציה שרצה",
    kicker="זרימת אירוע",
    exhibit={"type": "diagram", "data": {"kind": "steps", "style": "chevrons", "items": [
        {"title": "המשתמש", "text": "לוחץ על כפתור"},
        {"title": "Event", "text": "onClick"},
        {"title": "Handler", "text": "הפונקציה שרצה"}]}},
    bullets=B("Event: משהו שקורה בממשק", "Handler: הפונקציה שמגיבה לו"),
    animation={"build": "steps"},
    intent={"type": "know", "energy": 2, "serves": ["know:1"]},
    speakerNotes="שלוש חוליות. נראה כל אחת מהן בקוד של Welcome.",
    citations=c8(9)))

S.append(slide("welcome-event", "s-events", "concept", "Welcome מחברת את הכפתור לפונקציה עם onClick",
    kicker="Events · components/Welcome.jsx",
    layout="full-exhibit",
    exhibit=code(src=ST + "l8-2-events/src/components/Welcome.jsx", title="src/components/Welcome.jsx",
        steps=[(2, "Welcome מקבלת name מהאב, כמו בהרצאה הקודמת."),
               ("4-6", "handleClick: הפונקציה שתרוץ בלחיצה. היא מוגדרת בתוך הקומפוננטה, ולכן רואה את name."),
               (5, "alert עם תבנית מחרוזת: Hello ואחריו השם שהאב העביר."),
               (9, "onClick={handleClick}: מחברים את אירוע הלחיצה לפונקציה."),
               (10, "Say hello: הטקסט על הכפתור.")],
        explain={"onClick": "שם האירוע ב-React נכתב ב-camelCase: onClick ולא onclick.",
                 "`Hello ${name}`": "תבנית מחרוזת (template literal): ${name} מוחלף בערך."}),
    intent={"type": "know", "energy": 3, "serves": ["know:1"]},
    speakerNotes="שימו לב ש-handleClick משתמשת ב-name בלי לקבל אותו כפרמטר. היא מוגדרת בתוך Welcome, ולכן רואה את המשתנים שלה.",
    citations=c8(10)))

S.append(slide("events-live", "s-events", "evidence", "לחצו על Say hello",
    kicker="הרצה",
    layout="split",
    exhibit=dict(react(BUN, "l8-2", hint="הכפתור פותח alert עם השם Dana.", height=460), side="left"),
    bullets=B("App מעבירה name=\"Dana\" ל-Welcome", "הלחיצה מפעילה את handleClick"),
    intent={"type": "do", "energy": 4, "device": "try"},
    speakerNotes="ההרצה האמיתית של App עם ProductCard ו-Welcome. ללחוץ על הכפתור: ה-alert מציג Hello Dana. בשקף 12 בהרצאה מופיעה תמונה של אותו מסך.",
    citations=c8(12)))

S.append(slide("handler-quiz", "s-events", "concept", "onClick={handleClick} ולא onClick={handleClick()}",
    kicker="Event Handler · פונקציה שמופעלת באירוע",
    engagement=quiz("מה יקרה אם נכתוב <button onClick={handleClick()}>?",
        [("a", "אותו דבר: ה-alert יופיע בלחיצה"), ("b", "ה-alert יופיע מיד כשהקומפוננטה מצוירת, ולא בלחיצה"),
         ("c", "שגיאת תחביר"), ("d", "הכפתור לא יוצג")],
        "b",
        "נכון: הסוגריים מפעילים את הפונקציה עכשיו. בלי סוגריים, מעבירים ל-React איזו פונקציה להפעיל בזמן לחיצה.",
        "handleClick() מפעיל את הפונקציה כבר בזמן הציור. כדי ש-React יפעיל אותה בלחיצה, מעבירים את הפונקציה עצמה: handleClick.",
        cue="אפשר להדגים ב-Vite: להוסיף () ולראות את ה-alert קופץ בטעינה."),
    links=[{"to": "callback", "label": "מה זה Callback?", "kind": "detail"}],
    intent={"type": "do", "energy": 4, "device": "choice"},
    speakerNotes="זו הטעות השנייה הכי נפוצה. onClick={handleClick} אומר ל-React: זו הפונקציה, תפעיל אותה כשילחצו.",
    citations=c8(14)))

S.append(slide("callback", "s-events", "concept", "Callback: נותנים פונקציה למישהו אחר, והוא מפעיל אותה בזמן המתאים",
    kicker="להעמקה · Callback בסיסי",
    layout="full-exhibit",
    exhibit=code(src=SN + "callback-sayhello.jsx", title="Callback",
        steps=[("1-3", "sayHello היא פונקציה רגילה."),
               (5, "onClick מקבל את הפונקציה עצמה. React מפעיל אותה רק כשהמשתמש לוחץ.")]),
    bullets=B("בהרצאה 9: אותו רעיון, כדי שילד ידווח לאבא על אירוע"),
    animation={"place": {"parent": "handler-quiz", "x": 0.62, "y": 0.3, "scale": 0.2, "rotate": 3}},
    links=[{"to": "handler-quiz", "label": "חזרה", "kind": "back"}],
    intent={"type": "know", "energy": 2},
    speakerNotes="פונקציה היא ערך, כמו מספר או מחרוזת: אפשר להעביר אותה. זה הבסיס להעברת אירועים מילד לאב בהרצאה הבאה.",
    citations=c8(15)))

S.append(slide("vanilla", "s-events", "concept", "ב-HTML + JavaScript: מאתרים את האלמנט ומחברים אירוע בקוד",
    kicker="השוואה · הפרדה לפי טכנולוגיה",
    layout="split",
    exhibit=dict(code(src=SN + "l8-vanilla/script.js", title="script.js",
        steps=[(1, "מאתרים את הכפתור לפי ה-id שלו."),
               (2, "מחברים אליו את אירוע click.")]), side="left"),
    bullets=B("<button id=\"btn\">Hello</button>", "index.html: המבנה · script.js: ההתנהגות", mono=(0,)),
    intent={"type": "know", "energy": 2, "serves": ["know:1"]},
    speakerNotes="ככה עבדנו עד עכשיו: הכפתור בקובץ אחד, ההתנהגות בקובץ אחר, ו-id שמחבר ביניהם.",
    citations=c8(11)))

S.append(slide("react-sep", "s-events", "concept", "ב-React: הממשק והאירוע באותה קומפוננטה",
    kicker="השוואה · הפרדה לפי אחריות",
    layout="split",
    exhibit=dict(code(src=SN + "l8-react-welcome.jsx", title="Welcome.jsx",
        steps=[("2-4", "הפונקציה שמטפלת בלחיצה."),
               (6, "החיבור לאירוע כתוב ישירות על הכפתור, בלי id ובלי getElementById.")]), side="left"),
    bullets=B("React לא מבטל הפרדת אחריות", "הממשק וההתנהגות שלו מאוגדים יחד", "לוגיקה אפשר להפריד לפי הצורך"),
    intent={"type": "feel", "energy": 3, "device": "contrast"},
    speakerNotes="ההפרדה לא נעלמה, היא זזה: במקום לפי סוג קובץ, לפי חלק בממשק. כל קומפוננטה אחראית על מה שהיא מציגה ועל איך שהוא מתנהג. הקוד כאן משוחזר משקף 11, שבו הטקסט ב-PDF הפוך.",
    links=[back_to_map()],
    citations=c8(11)))

# ------------------------------------------------------------------ state
S.append(slide("div-state", "s-state", "divider", "State: איך המסך זוכר ומתעדכן", dark=True,
    kicker="03 · State",
    bullets=B("Props מגיע מבחוץ · Event הוא פעולה · ומה זוכר את השינוי?"),
    background=photo("bg-l8-state"),
    intent={"type": "feel", "energy": 4, "device": "question"},
    speakerNotes="אם המשתמש לחץ על Add, איפה נשמר הנתון החדש? ואיך React יודע שצריך לעדכן את מה שמוצג? כאן נכנס State.",
    citations=c8(16)))

S.append(slide("state-cycle", "s-state", "concept", "משנים את המצב, והממשק מתעדכן מחדש",
    kicker="State + Render",
    exhibit={"type": "diagram", "data": {"kind": "steps", "style": "chevrons", "items": [
        {"title": "Event", "text": "onClick"},
        {"title": "setState", "text": "בקשה לשינוי"},
        {"title": "Render", "text": "הקומפוננטה רצה שוב"},
        {"title": "UI", "text": "המסך מתעדכן"}]}},
    bullets=B(("State", "מידע שהקומפוננטה זוכרת"), ("Render", "React מחשב מחדש מה צריך להופיע")),
    animation={"build": "steps"},
    intent={"type": "know", "energy": 3, "serves": ["know:2"]},
    speakerNotes="זה הרעיון המרכזי של היום: לא משנים את המסך ישירות. משנים את המצב, ו-React מצייר מחדש. הממשק הוא תוצאה של המצב הנוכחי.",
    citations=c8(17)))

S.append(slide("usestate-line", "s-state", "concept", "שורה אחת: ערך התחלתי, ערך נוכחי ופונקציית עדכון",
    kicker="פירוק השורה של useState",
    layout="full-exhibit",
    exhibit=code(code_text="const [count, setCount] = useState(0);", lang="jsx", check="statements", title="useState",
        explain={"useState(0)": "פונקציה של React. 0 הוא הערך ההתחלתי.",
                 "count": "הערך הנוכחי. משתמשים בו בתוך JSX.",
                 "setCount": "פונקציית העדכון ש-React מחזיר לנו. את השם setCount אנחנו בוחרים.",
                 "[count, setCount]": "פירוק מערך: useState מחזירה מערך של שני ערכים."},
        steps=[(1, "useState(0): פונקציה מוכנה של React. מקבלת ערך התחלתי ומחזירה מערך."),
               (1, "[count, setCount]: פירוק מערך. count הוא הערך הנוכחי, setCount היא פונקציית העדכון."),
               (1, "לא כותבים count = count + 1. משתמשים ב-setCount, וכש-State משתנה, React מרנדר מחדש.")]),
    intent={"type": "know", "energy": 3, "serves": ["know:2"]},
    speakerNotes="לרחף עם העכבר על כל חלק בשורה כדי לראות הסבר. setCount דומה ל-setter של מחלקה, אבל בנוסף גורמת לרנדור מחדש.",
    citations=c8(26)))

S.append(slide("counter", "s-state", "concept", "Counter: לחיצה מבקשת מ-React לעדכן את count",
    kicker="הסבר הקוד · components/Counter.jsx",
    layout="full-exhibit",
    exhibit=code(src=ST + "l8-3-state/src/components/Counter.jsx", title="src/components/Counter.jsx",
        steps=[(1, "מייבאים את useState מ-react."),
               (4, "מגדירים מצב: count מתחיל ב-0, ו-setCount תעדכן אותו."),
               ("6-8", "handleClick: מבקשת מ-React לעדכן את count לערך הבא."),
               (12, "Count: {count}: התצוגה תמיד מציגה את הערך הנוכחי של המצב."),
               ("13-15", "הכפתור Add מחובר ל-handleClick.")],
        explain={"setCount(count + 1)": "לא משנים את count ישירות: מבקשים מ-React לעדכן אותו."}),
    intent={"type": "know", "energy": 3, "serves": ["know:2"]},
    speakerNotes="מה קורה בלחיצה: onClick מפעיל את handleClick, handleClick קוראת ל-setCount, React מריץ את Counter שוב, ושורה 12 מציגה את הערך החדש.",
    citations=c8("18-19")))

S.append(slide("app-update", "s-state", "concept", "App מייבאת את Counter ומציגה אותה",
    kicker="נעדכן את הקובץ App.jsx",
    layout="full-exhibit",
    exhibit=code(src=ST + "l8-3-state/src/App.jsx", title="src/App.jsx",
        steps=[(1, "מייבאים את Counter."),
               (12, "<Counter />: הקומפוננטה מוצגת אחרי ProductCard ו-Welcome.")]),
    bullets=B("שורות 1 ו-12 הן הקוד מהשקף; השאר מהשלבים הקודמים"),
    intent={"type": "know", "energy": 2},
    speakerNotes="בשקף המקורי שאר הקובץ מוצג בשלוש נקודות. כאן הוא מלא, עם ProductCard ו-Welcome מהחלקים הקודמים, כדי שיהיה אפשר להריץ אותו.",
    citations=c8(20)))

S.append(slide("state-live", "s-state", "evidence", "לחצו על Add: המספר עולה בלי לטעון את הדף",
    kicker="הרצה",
    layout="split",
    exhibit=dict(react(BUN, "l8-3", hint="ProductCard, Welcome ו-Counter יחד.", height=520), side="left"),
    bullets=B("כל לחיצה: setCount → render", "↻ מאפס את ההדגמה"),
    intent={"type": "feel", "energy": 5, "device": "surprise"},
    speakerNotes="זו התשובה לשאלת הפתיחה: זוכרים את המספר ב-State ומציירים מחדש. אף שורה לא נגעה ב-DOM ידנית.",
    links=[{"to": "bridge", "label": "חזרה לשאלת הפתיחה", "kind": "back"}],
    citations=c8(21)))

S.append(slide("like-quiz", "s-state", "concept", "LikeButton: מה משתנה אחרי הלחיצה?",
    kicker="תרגול קצר",
    layout="split",
    exhibit=dict(code(src=ST + "l8-4-like/src/LikeButton.jsx", lines="3-13", title="LikeButton.jsx"), side="left"),
    engagement=quiz("מה מופיע על הכפתור אחרי לחיצה אחת?",
        [("a", "Like"), ("b", "Liked"), ("c", "true"), ("d", "Like ואז Liked לסירוגין")],
        "b",
        "נכון: setLiked(true), ואז render מחדש.",
        "liked מתחיל ב-false. הלחיצה מבקשת setLiked(true), React מצייר מחדש, והתנאי liked ? \"Liked\" : \"Like\" מחזיר Liked. לחיצה נוספת לא מחזירה ל-Like."),
    links=[{"to": "like-live", "label": "לנסות", "kind": "detail"}],
    intent={"type": "do", "energy": 4, "device": "choice"},
    speakerNotes="לשאול את הכיתה לפני החשיפה: מהו ה-state, מהו ה-event, מהו ה-handler, והאם יהיה render מחדש? state הוא liked, event הוא onClick, handler הוא handleClick, וכן, יהיה render.",
    citations=c8(22)))

S.append(slide("like-live", "s-state", "evidence", "Like הופך ל-Liked, ונשאר",
    kicker="להעמקה · הרצה",
    layout="split",
    exhibit=dict(react(BUN, "l8-4", hint="לחיצה שנייה לא מחזירה ל-Like.", height=300), side="left"),
    bullets=B("setLiked(true) תמיד קובע true", "toggle היה נכתב setLiked(!liked)"),
    animation={"place": {"parent": "like-quiz", "x": 0.62, "y": 0.3, "scale": 0.2, "rotate": 3}},
    links=[{"to": "like-quiz", "label": "חזרה", "kind": "back"}],
    intent={"type": "feel", "energy": 3, "device": "surprise"},
    speakerNotes="אתגר לכיתה: לשנות שורה אחת כך שהכפתור יחליף בין Like ל-Liked בכל לחיצה.",
    citations=c8(22)))

S.append(slide("arrow", "s-state", "concept", "פונקציית חץ: אותה פעולה, בלי handleClick",
    kicker="כתיבת פונקציה חץ",
    layout="full-exhibit",
    exhibit=code(src=ST + "l8-5-arrow/src/components/Counter.jsx", lines="1-14", title="src/components/Counter.jsx",
        steps=[(4, "אותו מצב בדיוק: count ו-setCount."),
               (9, "() => setCount(count + 1): פונקציית חץ שנכתבת ישירות ב-onClick ומופעלת בלחיצה.")],
        explain={"() =>": "פונקציה בלי שם. React משתמש בה הרבה בתגובה לאירועים."}),
    bullets=B("הסרנו את handleClick · התוצאה על המסך זהה"),
    links=[{"to": "arrow-live", "label": "להריץ", "kind": "detail"}],
    intent={"type": "know", "energy": 3, "serves": ["know:2"]},
    speakerNotes="שימו לב: גם כאן לא כתוב onClick={setCount(count + 1)}, כי זה היה מפעיל מיד. החץ עוטף את הקריאה בפונקציה שתופעל בלחיצה.",
    citations=c8(23)))

S.append(slide("arrow-live", "s-state", "evidence", "אותו מונה, כתוב עם פונקציית חץ",
    kicker="להעמקה · הרצה",
    layout="split",
    exhibit=dict(react(BUN, "l8-5", hint="Counter עם onClick={() => setCount(count + 1)}.", height=320), side="left"),
    bullets=B("התנהגות זהה ל-Counter הקודם"),
    animation={"place": {"parent": "arrow", "x": 0.62, "y": 0.3, "scale": 0.2, "rotate": 3}},
    links=[{"to": "arrow", "label": "חזרה", "kind": "back"}],
    intent={"type": "do", "energy": 3, "device": "try"},
    speakerNotes="בשקף המקורי Counter מוגדרת בלי export; כאן הוספנו export default Counter בסוף הקובץ כדי להריץ אותה.",
    citations=c8(23)))

S.append(slide("render", "s-state", "concept", "רינדור הוא חישוב מחדש, לא בנייה מחדש של כל הדף",
    kicker="סיכום ביניים · מה זה רינדור?",
    exhibit={"type": "diagram", "data": {"kind": "steps", "style": "chevrons", "items": [
        {"title": "הסטייט השתנה", "text": "למשל אחרי בקשת עדכון"},
        {"title": "הקומפוננטה רצה שוב", "text": "React קורא שוב לפונקציה"},
        {"title": "המסך מתעדכן", "text": "לפי התוצאה החדשה בלבד"}]}},
    bullets=B("רינדור מחשב מה להציג לפי ה-state וה-props הנוכחיים",
              "React מעדכן בפועל רק את החלקים שצריכים להשתנות"),
    animation={"build": "steps"},
    intent={"type": "know", "energy": 2, "serves": ["know:2"]},
    speakerNotes="Render אינו בנייה מחדש של כל הדף. React מחשב את התוצאה החדשה ומשווה, ומעדכן רק את מה שהשתנה, כמו המספר במונה.",
    citations=c8(24)))

S.append(slide("when-state", "s-state", "concept", "אם שינוי הערך צריך לשנות את המסך, כנראה שזה State",
    kicker="מתי משתמשים ב-State?",
    exhibit={"type": "diagram", "data": {"kind": "compare",
        "left": {"title": "לא State", "tone": "bad", "items": ["כותרת קבועה", "טקסט סטטי", "מידע שמגיע ב-props ולא משתנה כאן", "עיצוב שאינו תלוי בפעולה"]},
        "right": {"title": "כן State", "tone": "good", "items": ["מספר לחיצות", "טקסט שהוקלד", "האם תפריט פתוח", "מוצר שנבחר", "מצב טעינה / שגיאה"]}}},
    intent={"type": "know", "energy": 3, "serves": ["know:2"]},
    speakerNotes="State הוא מידע שהקומפוננטה צריכה לזכור, ושינוי שלו צריך להשפיע על מה שמוצג. שאלה טובה לכל משתנה: אם הוא ישתנה, המסך צריך להשתנות?",
    links=[back_to_map()],
    citations=c8(25)))

# ------------------------------------------------------------------ hooks
S.append(slide("div-hooks", "s-hooks", "divider", "Hooks: פונקציות שנותנות לקומפוננטה יכולות של React", dark=True,
    kicker="04 · Hooks",
    bullets=B("useState · useReducer · useEffect"),
    background=photo("bg-l8-hooks"),
    intent={"type": "feel", "energy": 3, "device": "contrast"},
    speakerNotes="כבר השתמשנו ב-Hook אחד: useState. עכשיו נכיר אחד נוסף, למצבים שבהם העדכון פחות פשוט.",
    citations=c8(27)))

S.append(slide("what-hook", "s-hooks", "concept", "Hook היא פונקציה מיוחדת של React",
    kicker="מהו Hook?",
    exhibit={"type": "diagram", "data": {"kind": "steps", "style": "cards", "items": [
        {"title": "useState", "text": "זיכרון משתנה לקומפוננטה"},
        {"title": "useReducer", "text": "ניהול State עם כמה סוגי פעולות"},
        {"title": "useEffect", "text": "טעינת נתונים וסינכרון חיצוני · בהמשך"}]}},
    bullets=B("יש Hooks נוספים, אבל לא נתמקד בהם בקורס"),
    animation={"build": "steps"},
    intent={"type": "know", "energy": 2, "serves": ["know:2"]},
    speakerNotes="שמם של כל ה-Hooks מתחיל ב-use. useEffect נלמד בהמשך הקורס.",
    citations=c8(27)))

S.append(slide("state-vs-reducer", "s-hooks", "concept", "useState אומר מה הערך החדש; useReducer אומר מה קרה",
    kicker="useReducer",
    exhibit={"type": "diagram", "data": {"kind": "compare",
        "left": {"title": "useState", "tone": "good", "items": ["setCount(count + 1);", "אומרים מה הערך החדש"]},
        "right": {"title": "useReducer", "tone": "good", "items": ["dispatch({ type: \"increment\" });", "אומרים מה קרה", "ה-reducer מחליט איך המצב ישתנה"]}}},
    bullets=B("Event → dispatch → reducer → New State → Render", mono=(0,)),
    intent={"type": "feel", "energy": 3, "device": "contrast", "serves": ["know:2"]},
    speakerNotes="כשהשינוי נהיה פחות פשוט, מפרידים בין האירוע לבין חוקי העדכון. הכפתור רק מודיע מה קרה; ה-reducer יודע מה לעשות עם זה.",
    citations=c8(28)))

S.append(slide("reducer-structure", "s-hooks", "concept", "ארבעה שמות בשורה אחת: state, dispatch, reducer, initialState",
    kicker="המבנה של useReducer",
    layout="full-exhibit",
    exhibit=code(code_text="import { useReducer } from 'react';\nconst [state, dispatch] = useReducer(reducer, initialState);",
        lang="jsx", check="none", title="useReducer",
        explain={"state": "המצב הנוכחי שמוצג במסך.",
                 "dispatch": "פונקציה ששולחת פעולה לעדכון.",
                 "reducer": "פונקציה שמחליטה איך לעדכן מצב.",
                 "initialState": "הערך ההתחלתי של המצב."},
        steps=[(2, "useReducer מקבל שני דברים: reducer וערך התחלתי."),
               (2, "ומחזיר שניים, כמו useState: המצב הנוכחי ופונקציה לעדכון, dispatch.")]),
    intent={"type": "know", "energy": 2, "serves": ["know:2"]},
    speakerNotes="אותה תבנית כמו useState: פירוק מערך של שני ערכים. ההבדל הוא שהעדכון עובר דרך reducer.",
    citations=c8(29)))

S.append(slide("reducer-fn", "s-hooks", "concept", "reducer מקבל מצב ופעולה, ומחזיר מצב חדש",
    kicker="פונקציית reducer",
    layout="full-exhibit",
    exhibit=code(src=SN + "reducer-long.js", title="reducer",
        steps=[(1, "state: המצב הנוכחי. action: מה קרה."),
               ("2-4", "increment: מחזירים מצב חדש, גדול ב-1."),
               ("6-8", "decrement: מחזירים מצב חדש, קטן ב-1."),
               (10, "פעולה לא מוכרת: מחזירים את המצב כמו שהוא.")]),
    intent={"type": "know", "energy": 3, "serves": ["know:2"]},
    speakerNotes="reducer לא משנה את state. הוא מחזיר ערך חדש, ו-React שומר אותו.",
    citations=c8(30)))

S.append(slide("reducer-full", "s-hooks", "concept", "הקוד השלם: שני כפתורים, reducer אחד",
    kicker="הקוד השלם · components/Counter.jsx",
    layout="full-exhibit",
    exhibit=code(src=ST + "l8-6-reducer/src/components/Counter.jsx", title="src/components/Counter.jsx",
        steps=[("3-7", "אותו reducer, כתוב בקצרה: if בשורה אחת."),
               (10, "count מאותחל ל-0, ו-dispatch היא הפונקציה ששולחת פעולות."),
               (15, "Add שולח { type: \"increment\" }."),
               (16, "Remove שולח { type: \"decrement\" }.")],
        explain={"dispatch({ type: \"increment\" })": "שולחים פעולה, לא ערך. ה-reducer מחליט את הערך."}),
    links=[{"to": "reducer-behind", "label": "מה קורה מאחורה?", "kind": "detail"}],
    intent={"type": "know", "energy": 3, "serves": ["know:2"]},
    speakerNotes="שני כפתורים, ואף אחד מהם לא יודע איך מחשבים את הערך החדש. כל ההחלטות במקום אחד: ה-reducer.",
    citations=c8(31)))

S.append(slide("reducer-behind", "s-hooks", "concept", "React מחזיק את ה-state בעצמו, ולכן לא שולחים אותו",
    kicker="להעמקה · מה קורה מאחורה?",
    exhibit={"type": "diagram", "data": {"kind": "steps", "style": "chevrons", "items": [
        {"title": "onClick", "text": "dispatch({ type: \"increment\" })"},
        {"title": "React", "text": "מעביר ל-reducer את ה-state ואת ה-action"},
        {"title": "reducer", "text": "מחזיר 1"},
        {"title": "count", "text": "1 · render"}]}},
    bullets=B("את השמות dispatch ו-reducer נתנו בהגדרה", "count מאותחל ל-0"),
    animation={"place": {"parent": "reducer-full", "x": 0.62, "y": 0.3, "scale": 0.2, "rotate": 3}, "build": "steps"},
    links=[{"to": "reducer-full", "label": "חזרה", "kind": "back"}],
    intent={"type": "know", "energy": 2},
    speakerNotes="אין צורך לשלוח את ה-state, כי React מחזיק את ה-state הנוכחי בעצמו, שנשמר ב-count.",
    citations=c8(32)))

S.append(slide("reducer-live", "s-hooks", "evidence", "Add ו-Remove עוברים דרך אותו reducer",
    kicker="הרצה",
    layout="split",
    exhibit=dict(react(BUN, "l8-6", hint="אפשר לרדת גם מתחת ל-0: ה-reducer לא מגביל.", height=320), side="left"),
    bullets=B("נסו להגיע ל-1-", "איך מוסיפים reset?"),
    intent={"type": "do", "energy": 4, "device": "try"},
    speakerNotes="אתגר: להוסיף כפתור Reset. צריך פעולה חדשה, ענף חדש ב-reducer, וכפתור ששולח אותה. ה-reducer מטפל בכל השאר.",
    citations=c8(31)))

S.append(slide("choose", "s-hooks", "concept", "שינוי פשוט: useState. כמה פעולות על אותו מצב: useReducer",
    kicker="בחירה בין useState ל-useReducer",
    engagement=quiz("טופס עם שדה טקסט אחד. איזה Hook מתאים לשמירת הטקסט?",
        [("a", "useState"), ("b", "useReducer"), ("c", "useEffect"), ("d", "אין צורך ב-Hook")],
        "a",
        "נכון: שינוי פשוט וישיר. useReducer מתאים כשיש כמה פעולות על אותו State, כמו increment, decrement ו-reset.",
        "טקסט שהוקלד הוא שינוי פשוט וישיר, ולכן useState. useReducer שווה את המאמץ כשיש כמה פעולות על אותו State."),
    links=[back_to_map()],
    intent={"type": "do", "energy": 4, "device": "choice"},
    speakerNotes="useState: האם כפתור מסומן, מספר לחיצות, טקסט שהוקלד. useReducer: increment, decrement, reset.",
    citations=c8(33)))

# ------------------------------------------------------------------ wrap
S.append(slide("props-vs-state", "s-wrap", "concept", "Props הם מה שקיבלתי; State הוא מה שאני מנהל",
    kicker="Props לעומת State",
    exhibit={"type": "table", "data": {"columns": ["", "Props", "State"], "rows": [
        ["מאיפה", "מגיעים מהאב", "שייכים לקומפוננטה"],
        ["שינוי", "Read-only עבור הילד", "משתנים באמצעות setter"],
        ["תפקיד", "מעבירים מידע", "זוכרים מידע משתנה"]]}},
    intent={"type": "know", "energy": 3, "serves": ["know:0", "know:2"]},
    speakerNotes="אם ילד רוצה לשנות props, זה סימן שהמידע צריך להיות State אצל האב. על זה נדבר בהרצאה הבאה.",
    citations=c8(34)))

S.append(slide("summary", "s-wrap", "concept", "שש מילים מחזיקות את השיעור",
    kicker="סיכום השיעור",
    exhibit={"type": "diagram", "data": {"kind": "steps", "style": "cards", "items": [
        {"title": "Props", "text": "מידע או פונקציה שמועברים מבחוץ"},
        {"title": "Event", "text": "פעולה בממשק, למשל לחיצה"},
        {"title": "Handler", "text": "פונקציה שמופעלת בעקבות אירוע"},
        {"title": "Callback", "text": "פונקציה שמעבירים כדי שתופעל מאוחר יותר"},
        {"title": "State", "text": "מידע שהקומפוננטה זוכרת"},
        {"title": "Render", "text": "חישוב מחדש של התצוגה"}]}},
    animation={"build": "steps"},
    intent={"type": "know", "energy": 3, "serves": ["know:0", "know:1", "know:2"]},
    speakerNotes="כל אחת מהמילים האלה היא חוליה בשרשרת שנראה בשקף הבא.",
    citations=c8(35)))

S.append(slide("chain", "s-wrap", "concept", "Event → Handler → setState → Render → UI",
    kicker="השרשרת המרכזית",
    exhibit={"type": "diagram", "data": {"kind": "steps", "style": "chevrons", "items": [
        {"title": "Event", "text": "המשתמש לוחץ"},
        {"title": "Handler", "text": "handleClick"},
        {"title": "setState", "text": "setCount(count + 1)"},
        {"title": "Render", "text": "Counter רצה שוב"},
        {"title": "UI", "text": "Count: 1"}]}},
    animation={"build": "steps"},
    intent={"type": "feel", "energy": 4, "device": "vision", "serves": ["know:2", "feel"]},
    speakerNotes="אם זוכרים דבר אחד מהיום: לא משנים את המסך, משנים את המצב. React דואג לכל השאר.",
    citations=c8(35)))

S.append(slide("close", "s-wrap", "close", "עד השיעור הבא: מונה עם Add, Remove ו-Reset", dark=True,
    kicker="מה עושים עכשיו",
    bullets=B("מוסיפים Counter עם useState לפרויקט Vite",
              "כותבים אותו מחדש עם useReducer ומוסיפים reset",
              "מוצאים בפרויקט הקורס נתון אחד שצריך להיות State"),
    background=photo("bg-l8-close"),
    animation={"reveals": [{"step": 1, "show": ["bullet:0"]}, {"step": 2, "show": ["bullet:1"]}, {"step": 3, "show": ["bullet:2"]}]},
    intent={"type": "do", "energy": 4, "device": "first-step", "serves": ["do"]},
    speakerNotes="הצעד הראשון: להעתיק את Counter מהשקף לפרויקט מהשבוע שעבר ולהריץ. בהרצאה 9 נשתמש ב-callback כדי שילד ידווח לאבא על אירוע.",
    citations=c8(35)))

secs = sections_from(S, [
    ("s-start", "פתיחה", None),
    ("s-props", "Props", "האב נותן, הילד מציג"),
    ("s-events", "Events", "onClick · Handler · Callback"),
    ("s-state", "State", "useState · Render"),
    ("s-hooks", "Hooks", "useReducer · dispatch"),
    ("s-wrap", "סיכום", "Props מול State · השרשרת"),
])

photos = ["bg-l8-cover", "bg-l8-props", "bg-l8-events", "bg-l8-state", "bg-l8-hooks", "bg-l8-close"]
usage = {"bg-l8-cover": ["cover"], "bg-l8-props": ["div-props"], "bg-l8-events": ["div-events"],
         "bg-l8-state": ["div-state"], "bg-l8-hooks": ["div-hooks"], "bg-l8-close": ["close"]}

bp = {
    "meta": {"title": "הרצאה 8: Props, Events ו-State", "subtitle": "קומפוננטה שמקבלת מידע, מגיבה, זוכרת ומציירת מחדש",
             "authors": ["מבוסס על הרצאה 8 של ד\"ר אורלי ברזילי, תכנות WEB"], "event": "תכנות WEB",
             "date": "2026-12-09", "language": "he", "rtl": True, "aspect": "16:9", "durationMinutes": 90,
             "audience": {"who": "סטודנטים לתואר בקורס תכנות WEB", "expertise": "informed", "goal": "learn",
                          "profile": "סטודנטים שלמדו HTML, CSS ו-JavaScript ושמעו מבוא ל-React וקומפוננטות",
                          "priorKnowledge": "קומפוננטות, עץ רכיבים, props בסיסיים, Vite (הרצאה 7)",
                          "motivation": "לבנות ממשק שמגיב למשתמש בפרויקט הקורס"},
             "deliveryMode": "live-talk", "tone": "ברור, מעשי, צעד אחרי צעד",
             "accessibility": {"reducedMotion": False}},
    "narrative": {"scaffold": "workshop",
                  "throughline": "ב-React לא משנים את המסך ישירות: אירוע מפעיל פונקציה, הפונקציה מעדכנת State, ו-React מצייר מחדש.",
                  "ask": "לכתוב מונה עם useState, ואז עם useReducer ו-reset.",
                  "objectives": {"know": ["איך הילד מקבל props: אובייקט אחד, פירוק או גישה דרך props",
                                          "איך מחברים אירוע לפונקציה עם onClick, ולמה בלי סוגריים",
                                          "State ו-Render: useState מעדכן מצב ו-React מצייר מחדש; useReducer כשיש כמה פעולות"],
                                 "feel": {"from": "ממשק שמשתנה דורש לגעת ב-DOM", "to": "משנים מצב, והממשק מתעדכן לבד"},
                                 "do": {"action": "לכתוב Counter עם useState ועם useReducer", "when": "עד השיעור הבא",
                                        "firstStep": "להעתיק את Counter לפרויקט Vite מהשבוע שעבר ולהריץ"}}},
    "design": design(),
    "sources": [
        {"id": "lec8", "title": "הרצאה 8: events, props ו-state ראשוני", "shortTitle": "הרצאה 8",
         "kind": "pdf", "creator": "ד\"ר אורלי ברזילי", "file": {"name": "ריאקט_-_הרצאה_8.pdf"},
         "accessedAt": "2026-12-09", "notes": "שקף 11: הקוד ב-PDF מופיע בכיוון הפוך; שוחזר ב-code/snippets"}],
    "sections": secs,
    "slides": S,
    "navigation": {"mode": "canvas", "hubSlideId": "map", "startSlideId": "cover",
                   "canvas": {"layout": "auto", "depth": False, "spacing": 0.35}},
    "assets": assets_for(photos, usage),
}


def glue(x):
    """keep a Hebrew prefix + hyphen on the same line as the Latin word after it (word joiner U+2060)"""
    if isinstance(x, str):
        return re.sub(r'(?<=[א-ת])-(?=[A-Za-z])', '-⁠', x)
    if isinstance(x, list):
        return [glue(v) for v in x]
    if isinstance(x, dict):
        return {k: (v if k in ("code", "src", "path") else glue(v)) for k, v in x.items()}
    return x


write(glue(bp), os.path.join(ROOT, "lecture8-he.blueprint.json"))
