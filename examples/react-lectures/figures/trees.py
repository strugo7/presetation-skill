# -*- coding: utf-8 -*-
"""Component-tree figures for the React lectures (SVG, deck palette). Redrawn from the lecturer's diagrams
(lecture 7 slides 10, 11, 31, 39) so they stay sharp on a projector and the Hebrew renders right-to-left.

    python3 figures/trees.py            -> assets/tree-*.svg
"""
import os
from xml.sax.saxutils import escape as E

INK, MUTE, ACC, ACC2, HAIR, DARK = "#0F1E2C", "#4F6072", "#087EA4", "#E0703A", "#C9D6E2", "#0D1B2A"
FILL = {"root": DARK, "mid": "#E3F2F8", "leaf": "#FFFFFF", "hot": "#FFF1E8"}
FONT = "Assistant, 'Segoe UI', Arial, sans-serif"
MONO = "'JetBrains Mono', Menlo, Consolas, monospace"


def node(name, sub=None, kids=(), edge=None, kind=None, extra=None):
    return {"name": name, "sub": sub, "kids": list(kids), "edge": edge, "kind": kind, "extra": extra}


def layout(root, bw, bh, gx, gy):
    """leaf-count layout: x of each node = centre of its leaves; returns width, height."""
    leaves = [0]

    def walk(n, depth):
        n["depth"] = depth
        if not n["kids"]:
            n["x"] = leaves[0] * (bw + gx) + bw / 2; leaves[0] += 1
        else:
            for k in n["kids"]:
                walk(k, depth + 1)
            n["x"] = (n["kids"][0]["x"] + n["kids"][-1]["x"]) / 2
        n["y"] = depth * (bh + gy) + bh / 2

    walk(root, 0)
    depth = max_depth(root)
    return leaves[0] * (bw + gx) - gx, (depth + 1) * (bh + gy) - gy


def max_depth(n):
    return max([n["depth"]] + [max_depth(k) for k in n["kids"]])


def render(root, path, bw=330, bh=96, gx=40, gy=150, pad=30, sub_below=True, title=None, fs=31, padx=150):
    w, h = layout(root, bw, bh, gx, gy)
    sub_h = 64 if sub_below else 0
    top = pad + (60 if title else 0)
    W, H = w + 2 * padx, h + top + pad + sub_h
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}" font-family="{FONT}">',
         f'<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
         f'<path d="M0,0 L10,5 L0,10 z" fill="{MUTE}"/></marker></defs>']
    if title:
        o.append(f'<text x="{W/2:.0f}" y="{pad+34}" text-anchor="middle" font-size="34" font-weight="700" fill="{INK}" direction="rtl">{E(title)}</text>')

    def X(n): return padx + n["x"]
    def Y(n): return top + n["y"]

    def edges(n):
        for k in n["kids"]:
            x1, y1, x2, y2 = X(n), Y(n) + bh / 2, X(k), Y(k) - bh / 2
            ys = y1 + (sub_h - 6 if sub_below and n["sub"] else 0)
            my = (ys + y2) / 2
            o.append(f'<path d="M{x1:.0f},{ys:.0f} V{my:.0f} H{x2:.0f} V{y2-4:.0f}" fill="none" stroke="{MUTE}" stroke-width="3" marker-end="url(#ar)"/>')
            if k["edge"]:
                lab = k["edge"]; muted = lab.startswith("ללא")
                o.append(f'<text x="{x2 + 14:.0f}" y="{my + 34:.0f}" font-size="26" font-weight="700" fill="{MUTE if muted else ACC}" '
                         f'font-family="{FONT if muted else MONO}"{" direction=\"rtl\" text-anchor=\"end\"" if muted else ""}>'
                         f'{E(lab)}</text>' if not muted else
                         f'<text x="{x2 - 14:.0f}" y="{my + 34:.0f}" font-size="24" fill="{MUTE}" direction="rtl" text-anchor="start">{E(lab)}</text>')
            edges(k)

    def boxes(n):
        kind = n["kind"] or ("root" if n["depth"] == 0 else "mid" if n["kids"] else "leaf")
        fill = FILL[kind]; txt = "#FFFFFF" if kind == "root" else INK
        stroke = ACC2 if kind == "hot" else (DARK if kind == "root" else ACC)
        x, y = X(n) - bw / 2, Y(n) - bh / 2
        o.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="{bw}" height="{bh}" rx="18" fill="{fill}" stroke="{stroke}" stroke-width="3"/>')
        ty = Y(n) + (0 if not n["extra"] else -12)
        o.append(f'<text x="{X(n):.0f}" y="{ty + 11:.0f}" text-anchor="middle" font-size="{fs}" font-weight="800" fill="{txt}" font-family="{MONO}">{E(n["name"])}</text>')
        if n["extra"]:
            o.append(f'<text x="{X(n):.0f}" y="{ty + 46:.0f}" text-anchor="middle" font-size="24" fill="{MUTE if kind != "root" else "#cfe3ee"}" font-family="{MONO}">{E(n["extra"])}</text>')
        if n["sub"]:
            if sub_below:
                o.append(f'<text x="{X(n):.0f}" y="{Y(n) + bh / 2 + 40:.0f}" text-anchor="middle" font-size="26" fill="{MUTE}" direction="rtl">{E(n["sub"])}</text>')
        for k in n["kids"]:
            boxes(k)

    edges(root); boxes(root)
    o.append("</svg>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(o))
    print("saved", path, f"{W:.0f}x{H:.0f}")


def chain(items, path, bw=560, bh=110, gap=150):
    """vertical parent -> child with a labelled arrow (lecture 7 slide 11)."""
    W, H = bw + 360, len(items) * bh + (len(items) - 1) * gap + 40
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">',
         f'<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{ACC}"/></marker></defs>']
    x = (W - bw) / 2
    for i, (name, sub, edge) in enumerate(items):
        y = 20 + i * (bh + gap)
        dark = i == 0
        o.append(f'<rect x="{x:.0f}" y="{y}" width="{bw}" height="{bh}" rx="18" fill="{DARK if dark else FILL["mid"]}" stroke="{DARK if dark else ACC}" stroke-width="3"/>')
        o.append(f'<text x="{W/2:.0f}" y="{y + 45}" text-anchor="middle" font-size="34" font-weight="800" font-family="{MONO}" fill="{"#fff" if dark else INK}">{E(name)}</text>')
        o.append(f'<text x="{W/2:.0f}" y="{y + 86}" text-anchor="middle" font-size="27" direction="rtl" fill="{"#cfe3ee" if dark else MUTE}">{E(sub)}</text>')
        if i < len(items) - 1:
            o.append(f'<line x1="{W/2:.0f}" y1="{y + bh + 6}" x2="{W/2:.0f}" y2="{y + bh + gap - 8}" stroke="{ACC}" stroke-width="5" marker-end="url(#ar)"/>')
            o.append(f'<text x="{W/2 + 26:.0f}" y="{y + bh + gap/2 + 10:.0f}" font-size="30" font-weight="800" font-family="{MONO}" fill="{ACC}">{E(items[i+1][2])}</text>')
    o.append("</svg>")
    open(path, "w", encoding="utf-8").write("\n".join(o)); print("saved", path)


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
    # lecture 7, slide 10: the product page as a component tree, with each component's responsibility
    render(node("ProductPage", kids=[
        node("ProductInfo", "מאגדת את פרטי המוצר והפעולות", kids=[
            node("ProductDetails", "מציגה מידע על המוצר"),
            node("SizeSelector", "בחירת מידה"),
            node("AddToCartButton", "מדווחת על אירוע הוספה", kind="hot")]),
        node("ProductGallery", "אחראית על תמונות המוצר")]),
        os.path.join(out, "tree-product-page.svg"))
    # lecture 7, slide 31: what flows down the ShopCo tree (props on the arrows)
    render(node("App", kids=[node("ProductPage", edge="ללא Props", kind="root", kids=[
        node("ProductInfo", edge="product", kids=[
            node("ProductDetails", edge="product"),
            node("SizeSelector", edge="ללא Props"),
            node("AddToCartButton", edge="text", kind="hot")]),
        node("ProductGallery", edge="image, name")])]),
        os.path.join(out, "tree-shopco-props.svg"), sub_below=False, gy=110)
    # lecture 7, slide 39: client-side architecture (example by Dr. Naomi Unkelos-Shpigel, Braude College)
    render(node("APP", kids=[
        node("GUI management", kids=[node("LabeledInput"), node("Header", extra="nav + Logout")]),
        node("Purchase management", kids=[node("ViewCatalog", extra="search + addToCart"), node("viewCart", extra="edit"), node("Checkout", extra="pay")]),
        node("User management", kids=[node("Register", extra="forgotPassword"), node("Login"), node("viewProfile", extra="edit")])]),
        os.path.join(out, "tree-client-architecture.svg"), bw=300, bh=110, gx=26, gy=110, sub_below=False, fs=26, padx=30)
    # lecture 7, slide 11: information flows from the parent to the child
    chain([("ProductPage", "מחזיקה את נתוני המוצר", None), ("ProductInfo", "מקבלת product ומציגה פרטים", "props: product")],
          os.path.join(out, "flow-parent-child.svg"))
