from linguaflow import tools as T


def fake_model(reply):
    def ask_fn(model, system, user, **kw):
        return reply(system, user)

    return ask_fn


def test_protect_and_restore():
    text = "Dear Ayesha, your visa fee of £490 is due on 12/03/2027. Ref UKV-123456. Email info@example.com"
    safe, table = T.protect(text, ["Ayesha"])
    assert "£490" not in safe and "Ayesha" not in safe and "⟦1⟧" in safe and len(table) >= 5
    back, lost = T.restore(safe, table)
    assert back == text and lost == []
    back2, lost2 = T.restore(safe.replace("⟦2⟧", ""), table)
    assert lost2


def test_translate_protected_keeps_markers_and_flags():
    def reply(system, user):
        body = user.split("TEXT:\n", 1)[1] if "TEXT:\n" in user else user.split("DRAFT:\n")[-1]
        return "TRANSLATED: " + body

    r = T.translate_protected(
        "Ayesha, pay £490 by 12/03/2027 for the visa.",
        "English",
        "Roman Urdu",
        names=["Ayesha"],
        glossary={"visa": "visa"},
        ask_fn=fake_model(reply),
    )
    assert "£490" in r.text and "Ayesha" in r.text and "12/03/2027" in r.text
    assert any("immigration" in n for n in r.notes)


def test_checks_and_back_translation():
    assert T.completeness("One. Two. Three. Four. Five.", "One.")
    assert T.sensitive("Take 500 mg twice a day") == "medical" and T.sensitive("hello") is None
    assert T.glossary_misses("The CAS letter", "Khat", {"CAS": "CAS"}) == ["CAS -> CAS"]
    bt = T.back_translation(
        "The fee is 490 pounds",
        "Fees 490 pound",
        "English",
        "Roman Urdu",
        ask_fn=fake_model(lambda s, u: "The fee is 490 pounds"),
    )
    assert bt["word_overlap"] == 1.0 and not bt["look_again"]
    assert T.name_kept("Ali met Sara", "Ali ne Sara se mulaqat ki", ["Ali", "Sara"]) == 1.0


def test_files_report_learning(tmp_path):
    srt = "1\n00:00:01,000 --> 00:00:03,000\nHello there\n\n2\n00:00:04,000 --> 00:00:06,000\nSee you\n"
    out = T.translate_srt(srt, lambda s: s.upper())
    assert "00:00:04,000 --> 00:00:06,000\nSEE YOU" in out
    assert T.translate_text_file("a\n\nb", str.upper) == "A\n\nB"
    from docx import Document

    d = Document()
    d.add_paragraph("Hello")
    d.save(str(tmp_path / "a.docx"))
    assert T.translate_docx(tmp_path / "a.docx", tmp_path / "b.docx", lambda s: "Salam") == 1
    assert Document(str(tmp_path / "b.docx")).paragraphs[0].text == "Salam"
    rep = T.quality_report([{"source": "Pay 490", "translation": "Ada karein", "target": "Roman Urdu", "notes": []}])
    assert "no: 490" in rep and "1 for a person" in rep
    assert T.daily(0)[1].startswith("Assalam") and T.daily(1, "quran")[1] == "Rabb"
    assert len(T.quiz("quran", 3)) == 3
