"""Step 1 browser controls. Only read DOM state to guide real keystrokes."""
import re


def check_names(page, stage):
    # Chromium's accessibility tree excludes hidden controls and includes native
    # disclosures. Inspect names only, never log field values or page contents.
    session = page.context.new_cdp_session(page)
    try:
        nodes = session.send("Accessibility.getFullAXTree")["nodes"]
    finally:
        session.detach()
    roles = {"link", "button", "textbox", "searchbox", "checkbox", "radio",
             "combobox", "spinbutton", "DisclosureTriangle", "dialog", "tab", "switch"}
    controls = [n for n in nodes if not n["ignored"] and n["role"]["value"] in roles]
    assert controls, f"{stage}: no accessible controls"
    missing = [n["role"]["value"] for n in controls if not n.get("name", {}).get("value", "").strip()]
    assert not missing, f"{stage}: unnamed controls {missing}"


class Controls:
    def __init__(self, keys=False):
        self.keys = keys

    def reach(self, target):
        from playwright.sync_api import expect
        expect(target).to_be_visible()
        expect(target).to_be_enabled()
        expect(target).to_have_accessible_name(re.compile(r"\S"))
        if self.keys:
            for _ in range(120):
                if target.evaluate("el => el === document.activeElement"):
                    return
                target.page.keyboard.press("Tab")
            raise AssertionError(f"Tab could not reach {target}")

    def activate(self, target):
        self.reach(target)
        if self.keys:
            target.page.keyboard.press("Enter")
        else:
            target.click()

    def choose(self, target, label):
        self.reach(target)
        if self.keys:
            target.page.keyboard.press("Home")
            for _ in range(target.locator("option").count()):
                if target.locator("option:checked").inner_text() == label:
                    break
                target.page.keyboard.press("ArrowDown")
        else:
            target.select_option(label=label)
        assert target.locator("option:checked").inner_text() == label

    def check(self, target):
        self.reach(target)
        if not self.keys:
            target.check()
        elif not target.is_checked():
            target.page.keyboard.press("Space")
        assert target.is_checked()

    def write(self, target, text):
        self.reach(target)
        if not self.keys:
            target.fill(text)
            return
        keyboard = target.page.keyboard
        # The suggested title may already be selected, or the caret may be
        # anywhere in it. Select the whole single-line suggestion with arrows.
        length = len(target.input_value())
        for _ in range(length):
            keyboard.press("ArrowLeft")
        for _ in range(length):
            keyboard.press("Shift+ArrowRight")
        keyboard.type(text)
        assert target.input_value() == text

    def edit(self, page, before, after):
        editor = page.locator("#rich .ProseMirror")
        paragraph = editor.locator(":scope > p").filter(has_text=before)
        paragraph.wait_for()
        self.reach(editor)
        if self.keys:
            # The fixture contains short, plain paragraphs. Move from either
            # side of the desired paragraph without setting a DOM selection.
            for _ in range(400):
                direction = paragraph.evaluate("""p => {
                    const s = getSelection(), start = p.firstChild;
                    if (s.focusNode === start) return s.focusOffset ? -1 : 0;
                    return start.compareDocumentPosition(s.focusNode) & 4 ? -1 : 1;
                }""")
                if not direction:
                    break
                page.keyboard.press("ArrowLeft" if direction < 0 else "ArrowRight")
            else:
                raise AssertionError("Arrows could not reach paragraph start")
        else:
            paragraph.click(position={"x": 6, "y": 8})
            page.keyboard.press("Home")
        for _ in before:
            page.keyboard.press("Shift+ArrowRight")
        assert page.evaluate("getSelection().toString()") == before
        if self.keys:
            page.keyboard.type(after)
        else:
            page.keyboard.insert_text(after)
        editor.locator(":scope > p").filter(has_text=after).wait_for()
