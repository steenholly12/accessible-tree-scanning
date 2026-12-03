"""Poster v1.20 ON v1.19 (keeps everything in it). 2026-12-03.

Review fixes (outside review pasted by the author) + plain-language rewrite of the prose, following the most-starred
humanizer guidance on GitHub (blader/humanizer: no not-X-but-Y, closers, triads, dashes, inflated words) and the
author's own essay voice (first-person "we", methods in the order done, "We found ...", concrete numbers).

  1  abstract: says plainly that Biosphere 2 was a separate camera-scan study, and the four-tool comparison was at
     the two Cal Poly sites (was: "at each site ... scanned with each method")
  2  statistics: map height cells now lead with % error (relative RMSE, the graded statistic), mean offset below;
     key head defines % error; chart captions say they show the mean signed difference
  3  agreement vs accuracy: rows graded on agreement between two instruments (canopy cover, crown width, GEDI vs
     drone) are marked †, with a legend line explaining it
  4  Biosphere 2 row: "Position of matched plants", 54 of 116 matched (47%), mean offset 0.25 m
  5  Gaussian splatting: "reconstruction shown; measurement accuracy not yet validated"
"""
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

from poster_v117_edits import FIGS, POSTER, replace_picture, runs_of

SRC, DST = POSTER / "AGU2026_poster_v1.19.pptx", POSTER / "AGU2026_poster_v1.20.pptx"

ABSTRACT = (
    "Satellite missions such as GEDI map forest height worldwide, but their products are checked against trees "
    "measured on the ground, and most sites do not have survey-grade instruments or a field crew. We tested how well "
    "accessible scanning tools can supply that ground reference. At Biosphere 2, we first matched one whole-biome "
    "Matterport 3-D camera scan of the rainforest to a census of 116 coffee plants. We then compared four tools at two "
    "Cal Poly sites, an open lemon orchard at Bartleson Ranch and a tall, mixed stand in the Cal Poly Arboretum: the "
    "Working Trees phone app (iPhone lidar), a walked Ouster backpack lidar, a YellowScan drone lidar and GEDI "
    "satellite lidar. At both sites we measured trees by hand (hypsometer height and tape diameter), matched each "
    "scanned tree to its field record by position, and compared height, crown width, canopy cover and trunk "
    "diameter. The camera scan placed 54 of the 116 plants (47%) a mean of 0.25 m from their surveyed positions but "
    "could not measure plant size. In the orchard both lidars found nearly every tree; in the Arboretum, where crowns "
    "overlap, they found about half. The phone app came closest to the hypsometer for height (6 to 19% error). "
    "Neither lidar measured trunk diameter accurately, and GEDI heights did not match drone heights at either site. "
    "We summarize the results in a capability map and a tool-selection guide that give each tool's accuracy, limits, "
    "cost and required skill.")
INTRO = (
    "GEDI and other satellite missions estimate forest height worldwide, and their products are validated against "
    "trees measured on the ground. Measuring one plot by hand takes 2 to 3 person-hours, so low-cost scanning tools "
    "could make ground reference data easier to collect. This work began at Biosphere 2 with one whole-biome 3-D "
    "camera scan of the rainforest. We then added a phone app, backpack lidar and drone lidar at two Cal Poly sites "
    "with different stand structure, to find where these tools agree with ground measurements and where they do not.")
GOAL = ("to compare tree height, crown width, canopy cover and trunk diameter from each tool with ground "
        "measurements, and to report each tool's error at each site.")
HEIGHT_CELLS = {   # (old big text, old small text) -> (new big, new small); % error = relative RMSE (class_table / method_offsets)
    " +0.44 m": (" 19% error", "mean +0.44 m · SD 0.30 m"), " +0.32 m": (" 6% error", "mean +0.32 m · SD 0.48 m"),
    " +0.50 m": (" 19% error", "mean +0.50 m · SD 0.22 m"), " +0.47 m": (" 16% error", "mean +0.47 m · SD 1.58 m"),
}
DAGGER_ROWS = {("Canopy cover", "backpack vs drone lidar"), ("Crown width", "backpack vs drone lidar"),
               ("Tree height", "GEDI satellite")}


def set_text(run_list, text):
    run_list[0].text = text
    for r in run_list[1:]:
        r.text = ""


def main():
    prs = Presentation(SRC)
    sh = prs.slides[0].shapes
    text = lambda s: s.text_frame.text if s.has_text_frame else ""
    by_name = {}
    for s in sh:
        by_name.setdefault(s.name, s)

    # 1. abstract + introduction (rewritten; review fix 1)
    set_text(runs_of(by_name["Abstract"]), ABSTRACT)
    intro = by_name["Introduction text"]
    paras = intro.text_frame.paragraphs
    set_text(paras[0].runs, INTRO)
    goal_p = next(p for p in paras if p.runs and p.runs[0].text.startswith("STUDY GOAL"))
    tail = [r for r in goal_p.runs if not r.text.startswith(("STUDY GOAL", ": "))]
    set_text(tail, GOAL)

    # 2. map height cells lead with the graded statistic
    n = 0
    for s in sh:
        ps = s.text_frame.paragraphs if s.has_text_frame else []
        if len(ps) == 2 and len(ps[0].runs) == 2 and ps[0].runs[1].text in HEIGHT_CELLS:
            big, small = HEIGHT_CELLS[ps[0].runs[1].text]
            ps[0].runs[1].text = big; set_text(ps[1].runs, small); n += 1
    assert n == 4, n
    head = by_name["Key head"]
    r0 = head.text_frame.paragraphs[0].runs[-1]
    new = head.text_frame.paragraphs[0].add_run()
    new.text = "   ·   % error = RMSE as % of mean field height (the graded statistic)"
    f = new.font; f.name = r0.font.name; f.size = r0.font.size; f.color.rgb = r0.font.color.rgb

    # 3. agreement-only rows marked †
    k = 0
    for s in sh:
        ps = s.text_frame.paragraphs if s.has_text_frame else []
        if len(ps) == 2 and (ps[0].text, ps[1].text) in DAGGER_ROWS:
            ps[1].runs[0].text = ps[1].runs[0].text + (" vs drone †" if ps[1].text == "GEDI satellite" else " †"); k += 1
    assert k == 3, k
    for i in (4, 5, 6):   # GEDI, canopy cover, crown width in the key
        p0 = by_name[f"Key {i}"].text_frame.paragraphs[0]
        rr = p0.add_run(); rr.text = " †"; ref = p0.runs[0].font
        rr.font.name = ref.name; rr.font.size = ref.size; rr.font.bold = True; rr.font.color.rgb = ref.color.rgb
    leg = by_name["Map legend"].text_frame
    p = leg.add_paragraph(); rr = p.add_run()
    rr.text = "† agreement between two instruments, not accuracy against a field reference"
    ref = leg.paragraphs[2].runs[0].font
    rr.font.name = ref.name; rr.font.size = Pt(20); rr.font.color.rgb = RGBColor.from_string("F1F3EC")

    # 4. Biosphere 2 row
    b2 = next(s for s in sh if "Plant identity" in text(s))
    ps = b2.text_frame.paragraphs
    ps[0].runs[1].text = " Position of matched plants"
    set_text(ps[1].runs, "54 of 116 matched (47%) · mean offset 0.25 m")

    # 5. Gaussian splatting status + B2 key-limit wording
    kl = next(s for s in sh if text(s).startswith("Key Limit"))
    for p in kl.text_frame.paragraphs:
        t = p.text
        if t.strip().startswith("In the whole-biome scan"):
            p.runs[0].text = ""      # keep the muted body style of the second run
            set_text(p.runs[1:], "Foliage often hid the coffee stems in the whole-biome scan; close-range photos "
                                 "showed the trunk more clearly.")
        elif t.startswith("*Close"):
            rs = p.runs
            rs[0].text = "*Close-Range Photo"
            tail = [r for r in rs[1:] if r.text not in (": ",)]
            set_text(tail, "3-D reconstruction; accuracy not yet validated.")
    card = next(s for s in sh if text(s).startswith("◆ Individual plants"))
    set_text(card.text_frame.paragraphs[-1].runs, "shown; accuracy not yet validated")

    # chart captions (mean signed difference) -> new images
    for i in (1, 2, 3):
        replace_picture(sh, by_name[f"Offset panel {i}"], FIGS / f"method_offsets_pct_{i}.png", f"Offset panel {i}")
    for r in runs_of(by_name["Offset legend symbols"]):
        if r.text.startswith("mean"):
            r.text = r.text.replace("mean", "mean difference", 1)

    ab = by_name["Abstract box"]; ab.height = ab.height + Inches(0.2)   # room for the longer abstract
    for s in sh:                                                       # introduction heading + text follow it down
        if s.name == "Introduction text" or (s.has_text_frame and s.text_frame.text.strip() == "INTRODUCTION"):
            s.top = s.top + Inches(0.15)

    prs.save(DST)
    print("saved", DST)


if __name__ == "__main__":
    main()
