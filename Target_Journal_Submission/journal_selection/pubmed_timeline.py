#!/usr/bin/env python3
"""Independent verification of submission-to-acceptance time for candidate journals.

Method: for each journal, sample research articles published (online/print) in a fixed
window from PubMed, read the PubMed history dates ``received`` and ``accepted``
(PubMedPubDate), and compute the distribution of (accepted - received) in calendar days.

Notes / limitations (reported in journal_verification.md):
  * Windowing on publication date (= acceptance window) avoids the right-censoring bias that
    windowing on received date would introduce.
  * Only articles whose PubMed record carries BOTH dates are used; coverage is reported.
  * received->accepted includes author revision time; it is *not* first-decision time.
"""
import csv, sys, time, statistics, json, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from datetime import date

EUT = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
WINDOW = "2024/07/01:2025/12/15[dp]"
EXCL = "NOT (review[pt] OR editorial[pt] OR comment[pt] OR letter[pt] OR news[pt] OR \"published erratum\"[pt] OR retraction of publication[pt] OR case reports[pt])"
MAX_PER_JOURNAL = 400

def get(url, data=None, tries=5):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": "journal-timeline-check/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:
            time.sleep(1.5 * (i + 1))
    raise RuntimeError("failed " + url)

def esearch(term, retmax):
    q = urllib.parse.urlencode({"db": "pubmed", "term": term, "retmax": retmax, "retmode": "json", "sort": "pub_date"})
    j = json.loads(get(EUT + "esearch.fcgi?" + q))
    return j["esearchresult"]["idlist"], int(j["esearchresult"]["count"])

def efetch(ids):
    out = []
    for i in range(0, len(ids), 150):
        chunk = ids[i:i + 150]
        data = urllib.parse.urlencode({"db": "pubmed", "id": ",".join(chunk), "retmode": "xml"}).encode()
        out.append(get(EUT + "efetch.fcgi", data=data))
        time.sleep(0.4)
    return out

def parse(xml_bytes):
    rows = []
    root = ET.fromstring(xml_bytes)
    for art in root.iter("PubmedArticle"):
        pmid = art.findtext(".//MedlineCitation/PMID")
        jt = art.findtext(".//Journal/Title")
        ab = art.findtext(".//Journal/ISOAbbreviation")
        dates = {}
        for pd in art.findall(".//PubmedData/History/PubMedPubDate"):
            st = pd.get("PubStatus")
            try:
                dates[st] = date(int(pd.findtext("Year")), int(pd.findtext("Month")), int(pd.findtext("Day")))
            except Exception:
                pass
        rows.append((pmid, jt, ab, dates.get("received"), dates.get("accepted")))
    return rows

def main(journals, outcsv, outjson):
    allrows, summary = [], []
    for ta in journals:
        term = f'"{ta}"[ta] AND {WINDOW} AND journal article[pt] {EXCL}'
        try:
            ids, count = esearch(term, MAX_PER_JOURNAL)
        except Exception as e:
            print("ERR", ta, e); continue
        rows = []
        if ids:
            for xb in efetch(ids):
                rows += parse(xb)
        d = []
        for pmid, jt, ab, rec, acc in rows:
            if rec and acc and acc >= rec:
                dd = (acc - rec).days
                d.append(dd)
                allrows.append([ta, pmid, jt, rec.isoformat(), acc.isoformat(), dd])
        s = {"journal_query": ta, "pubmed_matches": count, "fetched": len(rows), "with_both_dates": len(d),
             "journal_title_seen": rows[0][1] if rows else None}
        if len(d) >= 20:
            d.sort()
            q = statistics.quantiles(d, n=4)
            s.update(median=statistics.median(d), mean=round(statistics.mean(d), 1), q1=q[0], q3=q[2],
                     pct_le_72=round(100 * sum(x <= 72 for x in d) / len(d), 1),
                     pct_le_60=round(100 * sum(x <= 60 for x in d) / len(d), 1))
        summary.append(s)
        print(json.dumps(s), flush=True)
    with open(outcsv, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["journal_query", "pmid", "journal_title", "received", "accepted", "days"]); w.writerows(allrows)
    json.dump(summary, open(outjson, "w"), indent=1)

if __name__ == "__main__":
    js = [l.strip() for l in open(sys.argv[1]) if l.strip() and not l.startswith("#")]
    main(js, sys.argv[2], sys.argv[3])
