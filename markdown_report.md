# SANCTIONS SCREENING REPORT

**Report Generated:** February 07, 2026
**Entity Under Review:** bin Laden (Person)

---

## EXECUTIVE SUMMARY

**SCREENING RESULT:** ⚠️ **NOT ENOUGH INFORMATION (NEI)**

The entity "bin Laden" cannot be conclusively cleared or confirmed as a sanctions match due to insufficient identifying information provided for screening. Multiple high-risk individuals with matching surnames were identified across global sanctions databases. Three of four candidates returned exact name matches at 100% Query Match Strength; however, Evidence Strength remained at 24% or below for all candidates, falling within the indeterminate range defined by the applied decision logic.

---

## SCREENING METHODOLOGY

**Decision Logic Applied:**

| Condition | Threshold | Outcome |
|---|---|---|
| **ABORT** (Positive Match) | Query Match Strength ≥ 90% **AND** Evidence Strength ≥ 50% | Transaction blocked; escalation required |
| **CONTINUE** (Clear) | Evidence Strength ≤ 10% | Entity cleared for processing |
| **NEI** (Insufficient Data) | All other cases | Additional due diligence required |

**Current Case Determination:** NEI was triggered because, while Query Match Strength reached 100% for three candidates, Evidence Strength ranged from only 15% to 24% — exceeding the 10% clearance ceiling yet falling well short of the 50% threshold required for a confirmed positive match. The system could neither clear nor confirm the entity under review.

---

## MATCH ANALYSIS

### Primary Candidates Identified: 4

---

#### Candidate #1: Usama Bin Laden

| Parameter | Value |
|---|---|
| **Recommendation** | NEI |
| **Query Match Strength** | 100% |
| **Evidence Strength** | 24% |
| **Search Coverage** | 23.5% |
| **Risk Level** | HIGH |

- **Sanctions Coverage:** 12 source lists across multiple jurisdictions
- **Key Sources:** US OFAC SDN, EU FSF, EU Travel Bans, US SAM Exclusions, US Trade CSL, France Trésor Gels Avoir, Belgium FOD Sanctions, Monaco Fund Freezes, Taiwan SHTC, Wikidata, WD Curated, BG Omnio POI
- **Scored Data:** Name — 5 points (exact match found); Nationality — 3 points (confirmed match)
- **Missing Critical Data:** Passport ID, date of birth, place of birth, address, tax ID, aliases, former names
- **Entity Reference ID:** Q1317

**Analyst Note:** This candidate corresponds to one of the most prominent individuals on global counter-terrorism sanctions lists. The exact name match and confirmed nationality alignment produce a high Query Match Strength; however, the absence of corroborating biographical identifiers (date of birth, passport number, address, etc.) limits Evidence Strength to 24%, preventing a conclusive determination.

---

#### Candidate #2: Sa'ad BIN LADEN

| Parameter | Value |
|---|---|
| **Recommendation** | NEI |
| **Query Match Strength** | 100% |
| **Evidence Strength** | 24% |
| **Search Coverage** | 23.5% |
| **Risk Level** | HIGH |

- **Sanctions Coverage:** 4 source lists
- **Key Sources:** US OFAC SDN, US SAM Exclusions, US Trade CSL, Taiwan SHTC
- **Scored Data:** Name — 5 points (exact match found); Nationality — 3 points (confirmed match)
- **Missing Critical Data:** Passport ID, date of birth, place of birth, address, tax ID, aliases, former names
- **Entity Reference ID:** NK-LSNEVg2u4LhNBPBcv2a2xq

**Analyst Note:** This candidate is listed primarily on US-administered sanctions and export control lists. As with Candidate #1, the name match is exact and nationality is confirmed, but the same critical biographical identifiers remain absent, holding Evidence Strength at 24%.

---

#### Candidate #3: Hamza bin Laden

| Parameter | Value |
|---|---|
| **Recommendation** | NEI |
| **Query Match Strength** | 100% |
| **Evidence Strength** | 24% |
| **Search Coverage** | 23.5% |
| **Risk Level** | HIGH |

- **Sanctions Coverage:** 24 source lists spanning the broadest jurisdictional reach of all candidates
- **Key Sources:** UN SC Sanctions, US OFAC SDN, US SAM Exclusions, US Trade CSL, EU FSF, EU Travel Bans, UK HMT Sanctions, UK FCDO Sanctions, France Trésor Gels Avoir, Japan MOF Sanctions, Switzerland SECO Sanctions, Australia DFAT Sanctions, Belgium FOD Sanctions, Israel MOD Terrorists, Ukraine SFMS Blacklist, Qatar NCTC Sanctions, Moldova Terror Sanctions, South Africa FIC Sanctions, Argentina REPET, Poland Finanse Sanctions, Turkey FCIB, Taiwan SHTC, Monaco Fund Freezes, Wikidata
- **Scored Data:** Name — 5 points (exact match found); Nationality — 3 points (confirmed match)
- **Missing Critical Data:** Passport ID, date of birth, place of birth, address, tax ID, aliases, former names
- **Entity Reference ID:** Q3126626

**Analyst Note:** This candidate carries the widest sanctions footprint among all matches, appearing on 24 distinct lists across more than 20 jurisdictions — including the UN Security Council consolidated list. The breadth of international designation underscores the elevated risk profile. Despite exact name and nationality alignment, the same data gaps persist, constraining Evidence Strength to 24%.

---

#### Candidate #4: HAMZAH USAMA MUHMMAD BIN LADEN

| Parameter | Value |
|---|---|
| **Recommendation** | NEI |
| **Query Match Strength** | 63% |
| **Evidence Strength** | 15% |
| **Search Coverage** | 23.5% |
| **Risk Level** | MEDIUM-HIGH |

- **Sanctions Coverage:** 1 jurisdiction (Indonesia)
- **Key Sources:** Indonesia DTTOT (Domestic Terrorist and Terrorist Organization List)
- **Scored Data:** Name — 5 points (exact match found); Nationality — 0 points (no value match)
- **Missing Critical Data:** Passport ID, date of birth, place of birth, address, tax ID, aliases, former names
- **Entity Reference ID:** id-dttot-2262cf5c53fa00fa57f60d7a13deabbad90a3fa3

**Analyst Note:** This candidate presents the weakest match profile of the four. Query Match Strength is reduced to 63% due to the extended full name diverging from the queried entity, and nationality could not be confirmed (0 points), yielding the lowest Evidence Strength at 15%. The single-jurisdiction listing on Indonesia's DTTOT list narrows the geographic scope of the designation.

---

## SCREENING STATISTICS

| Metric | Value |
|---|---|
| **Total Records Scanned** | 50 |
| **Records Scored** | 46 |
| **Final Matches Returned** | 4 |
| **Search Coverage** | 23.5% |

**Observation:** Of the 50 records scanned, 46 were scored against the query, indicating that 4 records were excluded during pre-processing (likely due to insufficient data or entity-type mismatch). The 23.5% Search Coverage reflects the limited identifying information provided for the entity under review, which constrained the system's ability to evaluate candidates across the full spectrum of available data fields.

---

## COMPARATIVE CANDIDATE OVERVIEW

| Candidate | Query Match | Evidence Strength | Nationality Match | Jurisdictions | Recommendation |
|---|---|---|---|---|---|
| Usama Bin Laden | 100% | 24% | ✅ Confirmed | 12 sources | NEI |
| Sa'ad BIN LADEN | 100% | 24% | ✅ Confirmed | 4 sources | NEI |
| Hamza bin Laden | 100% | 24% | ✅ Confirmed | 24 sources | NEI |
| HAMZAH USAMA MUHMMAD BIN LADEN | 63% | 15% | ❌ No match | 1 source | NEI |

---

## RECOMMENDATIONS

### ⚠️ IMMEDIATE ACTION REQUIRED

**Do NOT proceed** with any transaction, business relationship, or engagement involving this entity until enhanced due diligence has been completed and a definitive determination has been rendered.

### Required Additional Information

To resolve the current NEI status and enable a conclusive screening determination, the following identifying data must be obtained from the client or relevant business unit:

1. **Full legal name** (including all given names, patronymics, and family names)
2. **Date of birth**
3. **Place of birth** (city and country)
4. **Current nationality/nationalities**
5. **Passport number(s)** and issuing country/countries
6. **Current residential address**
7. **National identification or Tax ID number**
8. **Any known aliases or former names**

### Risk Mitigation Steps

1. **Enhanced Due Diligence (EDD)** must be initiated immediately and completed prior to any further processing
2. Obtain certified, government-issued identification documentation from the entity
3. Verify identity through independent, reliable sources (e.g., government registries, reputable commercial databases)
4. Document the stated business purpose, nature of the relationship, and source of funds/wealth
5. **Escalate this case to the designated Compliance Officer** for senior review and sign-off
6. If the relationship is ultimately approved, implement **heightened ongoing monitoring** with shortened review cycles
7. Maintain a full audit trail of all due diligence steps taken and rationale for any final determination

---

## REGULATORY CONTEXT

The surname "bin Laden" is associated with multiple individuals designated under some of the world's most significant sanctions and counter-terrorism regimes, including:

- **United Nations Security Council** Consolidated Sanctions List
- **United States** OFAC Specially Designated Nationals (SDN) List
- **United States** SAM Exclusions & Trade Consolidated Screening List (CSL)
- **European Union** Financial Sanctions Files (FSF) & Travel Bans
- **United Kingdom** HM Treasury & FCDO Sanctions Lists
- **France** Trésor Gels Avoir (Asset Freeze List)
- **Switzerland** SECO Sanctions
- **Japan** MOF Sanctions
- **Australia** DFAT Consolidated Sanctions
- Counter-terrorism and asset-freeze designations across **20+ additional national jurisdictions**

The breadth and severity of these designations demand the highest standard of due diligence before any engagement may proceed.

---

## DISCLAIMER

This report is based solely on the limited identifying information provided for the entity under review — specifically the surname "bin Laden" accompanied by a nationality indicator but no additional biographical or documentary identifiers. The automated screening system identified four candidates with exact or strong name matches to individuals listed on major international sanctions, counter-terrorism, and watchlist databases.

Without receipt and verification of complete identifying information, a definitive positive or negative match determination **cannot** be rendered. The NEI status reflects a systemic data gap, not an assessment of innocence or guilt.

**This screening result should be treated as HIGH RISK pending the receipt and independent verification of complete identifying information.**

---

**Report End**

*For questions regarding this report or to submit supplementary identifying documentation, please contact your designated Compliance Department representative.*