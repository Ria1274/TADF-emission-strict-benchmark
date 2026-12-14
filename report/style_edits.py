"""Sentence-level style revisions (Wren and Martin: synthesis of short sentences, transformation for clarity,
deliberate voice, consistent tense, no ambiguous pronouns). Applied to every paragraph and list item by
report_text.blocks(); each revision must match exactly once, so a stale entry fails loudly."""

REWRITES = {
    "Second, they are organised in families. A typical paper reports":
        "Second, they are organised in families, since a typical paper reports",
    "Two broad families are used. Fingerprints record which small structural pieces are present.":
        "Two broad families of representation are in use, of which the first, the fingerprint, records which small "
        "structural pieces are present.",
    "This supports our choice of fixed representations and simple models, with the emphasis placed on evaluation.":
        "These findings support our choice of fixed representations and simple models, which allows the emphasis "
        "to fall on evaluation.",
    "It is fitted on a training set and judged on a test set of molecules that it has not seen.":
        "The model is fitted on a training set and judged on a test set of molecules that it has not seen.",
    "including its noise, and then predict new data poorly. This is overfitting.":
        "noise included, and yet predict new data poorly; this failure is called overfitting.",
    "A single deep tree overfits. A random forest grows":
        "Because a single deep tree overfits, a random forest grows",
    "Descriptors have very different scales":
        "Descriptors have widely different scales",
    "by a model that did not see it. We use k = 5.":
        "by a model that did not see it; in this work k = 5.",
    "Three descriptor sets were used. The generic set contains":
        "Three descriptor sets are used in this work. The generic set contains",
    "This is the strictest split and the closest to predicting a truly new molecule.":
        "Split E is therefore the strictest split and the closest to predicting a truly new molecule.",
    "This is the family structure that a random split exposes.":
        "These near-copies form the family structure that a random split exposes.",
    "Experiments 0 and 1 were run on split H and on splits A to E; Experiments 2 to 4 on splits A to E; "
    "Experiments 5 and 6 on split E only, which is the reference split because it is the most realistic test of a "
    "new molecule, not because of its error.":
        "Experiments 0 and 1 were run on split H and on splits A to E, and Experiments 2 to 4 on splits A to E only. "
        "Experiments 5 and 6 were run on split E alone, which serves as the reference split because it is the most "
        "realistic test of a new molecule, not because of its error.",
    "Its error rose by just 10% from A to E.":
        "Its error rose by only 10% from A to E.",
    "Ridge with the Morgan fingerprint behaved very differently":
        "Ridge with the Morgan fingerprint behaved quite differently",
    "It was accurate on the easy splits,":
        "The model was accurate on the easy splits,",
    "This supports the physical picture that":
        "This result supports the physical picture that",
    "because a minority of molecules carry very large errors.":
        "because a minority of molecules carry large errors.",
    "It was measured at 344 nm (3.604 eV)":
        "The molecule was measured at 344 nm (3.604 eV)",
    "It was measured and predicted at 504 nm":
        "This molecule was both measured and predicted at 504 nm",
    "Two cautions apply. Bit 1948":
        "Two cautions apply. First, bit 1948",
    "And these explanations describe what the model does":
        "Second, these explanations describe what the model does",
    "The ruler rose by 5%.":
        "The ruler, by contrast, rose by only 5%.",
    "The scaffold split did not help. Split B was":
        "The scaffold split did not make the test harder: split B was",
    "This was a surprise: the method of Huang and Cole":
        "This result was a surprise: the method of Huang and Cole",
    "Her questions about what the models had really learned":
        "Her questions about what the models had truly learned",
    "such as the random-split evaluation of Huang and Cole {cite:huang2026}; \"Partly\" marks a combination "
    "reported for non-TADF dyes, and only with a scaffold split {cite:greenman}; \"New\" marks a combination for "
    "which our search found no prior report; \"Ref.\" marks the median ruler, which serves as the reference "
    "baseline; and a dash marks a combination that was not run in this project.":
        "such as the random-split evaluation of Huang and Cole {cite:huang2026}, and \"Partly\" marks a "
        "combination reported for non-TADF dyes, and then only with a scaffold split {cite:greenman}. \"New\" marks "
        "a combination for which our search found no prior report, \"Ref.\" marks the median ruler, which serves "
        "as the reference baseline, and a dash marks a combination that was not run in this project.",
}


def apply(blocks, extra_texts=()):
    used = {k: 0 for k in REWRITES}

    def fix(t):
        for k, v in REWRITES.items():
            if k in t:
                used[k] += t.count(k)
                t = t.replace(k, v)
        return t

    out = []
    for b in blocks:
        if b[0] == "p":
            b = (b[0], fix(b[1])) + tuple(b[2:])
        elif b[0] in ("bullets", "numbered"):
            b = (b[0], [fix(x) for x in b[1]]) + tuple(b[2:])
        out.append(b)
    for lst in extra_texts:
        lst[:] = [fix(x) for x in lst]
    bad = {k: n for k, n in used.items() if n != 1}
    if bad:
        raise ValueError(f"style rewrites not matched exactly once: {bad}")
    return out
