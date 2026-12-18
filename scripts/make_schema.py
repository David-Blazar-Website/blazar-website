"""Write the site's structured data (schema.org JSON-LD) from the data files.

Search engines read these hidden blocks; visitors never see them.

  _includes/schema-person.html    Home page: who David is, and his profiles elsewhere
                                  (tells search engines they all describe the same person)
  _includes/schema-research.html  Research page: one ScholarlyArticle per published paper,
                                  with the journal DOI as the main version and any free copy
                                  listed as an earlier version or another copy

Run after editing data/research.yml or the profile list below, then commit the output:
    python3 scripts/make_schema.py
"""
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://davidblazar.com/"
PERSON_ID = SITE + "#david-blazar"

# Profiles that describe David himself. Keep in step with the social buttons on index.qmd.
PROFILES = [
    "https://education.umd.edu/directory/david-blazar",
    "https://scholar.google.com/citations?user=W73YpjsAAAAJ",
    "https://www.linkedin.com/in/david-blazar-69958ba",
    "https://bsky.app/profile/davidblazar.bsky.social",
    "https://edworkingpapers.com/users/david-blazar",
]

UMD = {
    "@type": "CollegeOrUniversity",
    "name": "University of Maryland, College Park",
    "url": "https://umd.edu",
}


def person():
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "@id": SITE + "#website",
                "url": SITE,
                "name": "David Blazar",
                "about": {"@id": PERSON_ID},
            },
            {
                "@type": "ProfilePage",
                "@id": SITE + "#profile",
                "url": SITE,
                "name": "David Blazar",
                "isPartOf": {"@id": SITE + "#website"},
                "mainEntity": {"@id": PERSON_ID},
            },
            {
                "@type": "Person",
                "@id": PERSON_ID,
                "name": "David Blazar",
                "url": SITE,
                "image": SITE + "files/headshot.jpg",
                "email": "mailto:dblazar@umd.edu",
                "jobTitle": "Malen Professor for Urban Education Policy",
                "worksFor": {
                    **UMD,
                    "department": {
                        "@type": "Organization",
                        "name": "College of Education",
                        "url": "https://education.umd.edu",
                    },
                },
                "affiliation": [
                    UMD,
                    {
                        "@type": "ResearchOrganization",
                        "name": "Maryland Equity Project",
                        "url": "https://marylandequityproject.org/",
                    },
                ],
                "knowsAbout": [
                    "Education policy",
                    "Economics of education",
                    "Teacher effectiveness",
                    "Teacher workforce racial diversity",
                    "Teacher coaching and development",
                ],
                "sameAs": PROFILES,
            },
        ],
    }


def split_authors(apa):
    """'Morris, W. T., Montana, S., & Blazar, D.' -> ['W. T. Morris', 'S. Montana', 'D. Blazar']"""
    s = re.sub(r",?\s*&\s*", ", ", apa.strip())
    parts = [p.strip() for p in s.split(",") if p.strip()]
    names, i = [], 0
    while i < len(parts):
        last = parts[i]
        initials = parts[i + 1] if i + 1 < len(parts) and re.fullmatch(r"([A-Z]\.\s*-?\s*)+", parts[i + 1]) else ""
        names.append(f"{initials} {last}".strip())
        i += 2 if initials else 1
    return names


def author_obj(name):
    if name.endswith("Blazar"):
        return {"@id": PERSON_ID}
    return {"@type": "Person", "name": name}


def article(p):
    link = p["link"]
    # "A, B, & C, with D, E, & F": names after "with" are contributors, not authors.
    main, _, rest = p["authors"].partition(", with ")
    doi = link.split("doi.org/")[1] if "doi.org/" in link else None
    a = {
        "@type": "ScholarlyArticle",
        "@id": link,
        "url": link,
        "headline": p["title"][:110],
        "name": p["title"],
        "author": [author_obj(n) for n in split_authors(main)],
        "isPartOf": {"@type": "Periodical", "name": p["journal"]},
    }
    if rest:
        a["contributor"] = [author_obj(n) for n in split_authors(rest)]
    if p.get("year"):
        a["datePublished"] = str(p["year"])
    if doi:
        a["identifier"] = {"@type": "PropertyValue", "propertyID": "DOI", "value": doi}
        a["sameAs"] = f"https://doi.org/{doi}"
    if p.get("open_access"):
        a["isAccessibleForFree"] = True
    if p.get("key_finding"):
        a["abstract"] = p["key_finding"]

    free = p.get("free_link") or (SITE + p["manuscript"] if p.get("manuscript") else None)
    if free:
        label = (p.get("free_label") or "").lower()
        copy = {"@type": "ScholarlyArticle", "url": free, "name": p.get("earlier_title") or p["title"]}
        if "earlier" in label or p.get("earlier_title"):
            # An earlier version (e.g. a working paper): this article is based on it.
            a["isBasedOn"] = copy
        else:
            # Another copy of the same article (accepted manuscript, etc.).
            a["workExample"] = copy
    return a


def research():
    papers = yaml.safe_load((ROOT / "data/research.yml").read_text())
    arts = [article(p) for p in papers if p.get("status") == "published" and p.get("link")]
    return {"@context": "https://schema.org", "@graph": arts}


def write(path, data):
    body = json.dumps(data, ensure_ascii=False, indent=1)
    (ROOT / path).write_text(
        "<!-- Generated by scripts/make_schema.py; edit the data files and re-run, don't edit by hand. -->\n"
        f'<script type="application/ld+json">\n{body}\n</script>\n'
    )
    print("wrote", path)


if __name__ == "__main__":
    write("_includes/schema-person.html", person())
    write("_includes/schema-research.html", research())
