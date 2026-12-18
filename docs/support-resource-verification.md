# Support resource verification

**Last verified: 18 December 2026.** Checked by reading the official pages listed here. Nobody called the numbers, so this confirms what the sources say, not that a call is answered.

The app's data is in `frontend/src/supportResources.js`. It claims 24-hour service only where the official source does.

## Summary

| Resource | Number | Status | Emergency service? | Hours in the source |
|---|---|---|---|---|
| Emergency Response Support System | 112 | Verified | **Yes** | Not stated |
| National Helpline Against Atrocities | 14566 | Verified | No | "round the clock" |
| Tele MANAS | 14416 | Verified | No | "24/7" |
| Women Helpline | 181 | Verified, one coverage detail open | Handles emergency and other calls | "24-hour" |
| National Legal Services Authority | 15100 | Verified, hours pending | No | Not stated |
| Medical assistance | 112 | Verified | Through 112 | Not stated |
| Witness Protection Scheme, 2018 | None | Verified | No | Not applicable |

## Details

### 112: Emergency Response Support System

- **Run by:** Ministry of Home Affairs, with a response centre in each State or Union Territory.
- **Purpose:** one number for police, health, fire, disaster, women, children and railway help.
- **Area:** the ministry's 2026 guidelines say the first phase was implemented "across all States and Union Territories".
- **Sources:** [MHA service page](https://www.mha.gov.in/emergency-response-support-system-erss), [ERSS 2.0 guidelines (PDF)](https://www.mha.gov.in/files/inline-documents/GuidelinesERSS20_03112026.pdf)
- **Corrected:** the previous link now opens the ministry's home page, so it was replaced.

### 14566: National Helpline Against Atrocities

- **Run by:** Ministry of Social Justice and Empowerment.
- **Purpose:** information and complaints under the Scheduled Castes and Scheduled Tribes (Prevention of Atrocities) Act.
- **Area:** "across the country in Hindi, English and regional language of the State/UTs".
- **Source:** [PIB release 1780741](https://pib.gov.in/PressReleasePage.aspx?PRID=1780741)
- **Official website:** nhapoa.gov.in. **Pending:** it did not respond on the day of the check.
- **Corrected:** it was labelled "Police assistance", which it is not.

### 14416: Tele MANAS

- **Run by:** Ministry of Health and Family Welfare.
- **Purpose:** mental-health support by phone.
- **Area:** "across the country"; callers choose a language.
- **Source:** [PIB release 1866498](https://pib.gov.in/PressReleasePage.aspx?PRID=1866498), from October 2022
- **Official website:** [telemanas.mohfw.gov.in](https://telemanas.mohfw.gov.in/). It loaded, but its numbers are not in the page text, so they were not confirmed there.
- **Pending:** sources write the second toll-free number differently, so the app does not show it.

### 181: Women Helpline

- **Run by:** Ministry of Women and Child Development, under Mission Shakti.
- **Purpose:** support for women affected by violence and information on government schemes.
- **Area:** "operational in 35 States and Union Territories", linked with 112.
- **Source:** [PIB release 2245904](https://pib.gov.in/PressReleasePage.aspx?PRID=2245904), from March 2026
- **Corrected:** the previous myScheme link refuses automated checks, so a page that could be read replaced it.
- **Pending:** the source does not name the region that is not covered.

### 15100: National Legal Services Authority

- **Purpose:** legal aid. Free representation depends on Section 12 of the Legal Services Authorities Act, 1987.
- **Area:** national.
- **Source:** [NALSA questions and answers](https://nalsa.gov.in/faqs/), which call 15100 the "NALSA Helpline Toll-Free Number"
- **Pending:** other websites say 24×7, but no official page read here does, so the app says the hours are not stated.

### Medical assistance

Points to 112 only. Local ambulance numbers differ, and none were verified.

### Witness Protection Scheme, 2018

- **Purpose:** explains where to apply. There is no helpline.
- **How to apply:** to "the Competent Authority of the concerned District where the offence is committed, through its Member Secretary".
- **Source:** [Delhi State Legal Services Authority](https://delhi.nalsa.gov.in/scheme/delhi-witness-protection-scheme-2018/)
- **Pending:** this is Delhi's page for a national scheme. Other States may have their own procedure.

## Checking again

1. Open each source and compare the number, hours and area.
2. Call the non-emergency numbers to confirm they work. **Never test 112.**
3. Update `checked` in `supportResources.js` and this page. If a source cannot be read, set `checked` to `null`; the app then shows "Not yet verified".

Repeat this before every demonstration.
