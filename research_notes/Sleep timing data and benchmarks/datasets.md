# Open free-living multi-night sleep timing datasets (no DUA/login)

Verified by direct download in this session unless marked "not verified". Tool budget was limited; coverage is not exhaustive.

## Which open datasets have per-night bedtime AND sleep onset AND wake for 5+ consecutive nights?

### Takeaway
No dataset I could verify has all of diary-style bedtime, sleep onset and wake for 5+ nights per person AND adolescents/students AND DLMO. The best open fit for the app test is the Fitabase/Mobius Fitbit data (24 people, per-night sleep episodes with minute-level asleep labels, so onset, wake and in-bed are derivable). MMASH has the right fields but only about 1 night per person. LifeSnaps and the Zenodo n=1 diary record are useful extras.

### Cited Findings
- **Crowd-sourced Fitbit datasets 03.12.2016-05.12.2016 (Fitabase/Mobius, the same data as the Kaggle "FitBit Fitness Tracker Data")** — Zenodo, CC BY 4.0, DOI 10.5281/zenodo.53894. Two zips, no login. Verified downloads: [4.12.16-5.12.16 zip, 25.3 MB](https://zenodo.org/api/records/53894/files/mturkfitbit_export_4.12.16-5.12.16.zip/content) and [3.12.16-4.11.16 zip, 20.4 MB](https://zenodo.org/api/records/53894/files/mturkfitbit_export_3.12.16-4.11.16.zip/content); record page [Zenodo 53894](https://zenodo.org/api/records/53894).
  - Verified in the 4.12.16-5.12.16 zip: `sleepDay_merged.csv` (cols Id, SleepDay, TotalSleepRecords, TotalMinutesAsleep, TotalTimeInBed), 24 people, 1 to 32 days each (I counted: median about 20; 12 people have 24 or more days, 8 have 5 or fewer... exact list of counts: 1,2,3,3,3,4,5,5,8,15,15,18,24,24,25,26,26,28,28,28,28,31,31,32). `minuteSleep_merged.csv` (cols Id, date, value, logId; value 1=asleep, 2=restless, 3=awake), 459 logIds across 24 people. Onset = first asleep minute and wake = last minute of a logId; logId start/end approximates in-bed and out-of-bed. No separate sleep-onset-latency field and no explicit bedtime (must be derived). No light or DLMO.
  - Population: Amazon Mechanical Turk respondents, adults, ages not provided in the files (not verified from paper). Timing measured by consumer Fitbit wrist wearable (algorithmic sleep detection).
  - Kaggle copy needs login (Kaggle "FitBit Fitness Tracker Data", Mobius); Zenodo is the login-free source. I found no confirmed GitHub mirror of the exact CSVs (a `gh` code search returned nothing; a web search surfaced only [an OpenML entry](https://api.openml.org/d/46101) listing "minuteSleep_merged.csv" with 198,559 rows, not verified) and [Fitabase's data dictionary](https://www.fitabase.com/media/1748/fitabasedatadictionary.pdf).
- **MMASH (PhysioNet, open access)** — [ZIP 23.8 MB](https://physionet.org/content/mmash/get-zip/1.0.0/) (verified HTTP 200; also `aws s3 sync --no-sign-request s3://physionet-open/mmash/1.0.0/`), license [ODbL v1.0](https://physionet.org/content/mmash/1.0.0/), DOI 10.13026/cerq-fc86. 22 healthy young adult males (age in `user_info.csv`; user_1 is 29). Inner zip `MMASH.zip` then `DataPaper/user_N/` with `sleep.csv`, `saliva.csv`, `Activity.csv`, `Actigraph.csv`, `RR.csv`, `questionnaire.csv`, `user_info.csv`. Verified `sleep.csv` columns: In Bed Date, In Bed Time, Out Bed Date, Out Bed Time, Onset Date, Onset Time, Latency, Efficiency, Total Minutes in Bed, TST, WASO, Number of Awakenings, etc. Date is day index (1 or 2), not calendar date. Covers about 24 h per person, so about 1 night (user_1 has 2 sleep rows, a night and a nap-like episode). Fails the 5+ nights requirement. Measured by wrist actigraphy plus questionnaire/diary.
  - `saliva.csv` has Cortisol NORM and Melatonin NORM at only two timepoints ("before sleep", "wake up"), normalized values. This is not DLMO.
- **LifeSnaps (Zenodo 6832242)** — [rais_anonymized.zip, 643 MB](https://zenodo.org/api/records/6832242/files/rais_anonymized.zip/content), CC BY 4.0, 71 participants, over 4 months, Fitbit Sense plus surveys/EMA, per [record](https://zenodo.org/records/6832242). I did not open the zip, so the sleep file columns and onset/wake fields are not verified. Fitbit sleep logs presumably give start/end per night. Adult/young-adult Europeans; age range not verified.
- **Zenodo "Personal actigraphy record" (n=1)** — [sleep-diary.txt](https://zenodo.org/api/records/4898822/files/sleep-diary.txt/content), plus raw.txt, processed.txt, sleep_statistics.csv; CC BY 4.0; [record](https://zenodo.org/records/4898822). Verified diary format: `BED TIME;GET UP TIME` per day (dd/mm/yyyy hh:mm:ss), starting 24/04/2021. Author is a 35-year-old male with an irregular schedule (bed times 16:15 to 19:15 in the first rows, so a shift/nap-heavy pattern). Only useful as a smoke test, n=1.
- **Apple Watch sleep-accel (PhysioNet)** — [ZIP 550 MB](https://physionet.org/content/sleep-accel/get-zip/1.0.0/), ODC-By v1.0, DOI 10.13026/hmhs-py35, [page](https://physionet.org/content/sleep-accel/1.0.0/). 31 usable subjects. The wrist data covers only one PSG night per subject (files are timestamps relative to PSG start), with labeled sleep stages for that night only. Not usable for multi-night timing: no diary, bedtime or multi-night labels.

### Inferences
- The Fitabase set is the only verified open source with 5+ consecutive nights for about 14 to 16 people and derivable bedtime/onset/wake. Treat the 24-person count with caution: 8 of 24 have 5 or fewer nights.
- Fitbit-derived "onset" is algorithmic, so it is noisier than diary or PSG onset.

### Gaps
- Did not find an open adolescent or college dataset with downloadable multi-night timing. Leads that exist only as papers (not confirmed as downloadable): [adolescent-to-college actigraphy, 343 participants](https://pmc.ncbi.nlm.nih.gov/articles/PMC6650269) and the [OSF-preregistered first-year college actigraphy project](https://osf.io/5xngv). Data availability was not checked.
- PMData (Simula, 16 people, Fitbit with sleep logs, reportedly CC BY 4.0) and the Notre Dame NetHealth Fitbit data were not verified: the Simula host returned a TLS error through the proxy and a 503 via WebFetch. Treat as unverified recall only; NetHealth likely needs an application.
- GLOBEM (multi-year college students with Fitbit sleep) is, to my recollection, credentialed via PhysioNet, so likely excluded; not verified here.
- Excluded for DUA/application: NSRR datasets (e.g. MESA, CFS, Sleep Heart Health, Wisconsin Sleep Cohort), NHANES-style accelerometer sets aside; I did not fetch NSRR terms in this session.

## Do any open datasets include adolescents/college students with irregular schedules?

### Takeaway
None verified as downloadable. The Mechanical Turk Fitbit and LifeSnaps are adult general-population; the Zenodo n=1 record has a very irregular schedule but is one adult.

### Cited Findings
- A Zenodo search listed records such as [aquatic activity and sleep in children and adolescents](https://zenodo.org/records/18443251) (cc-by-4.0, single xlsx) and [self-reported and accelerometry sleep in adolescents](https://zenodo.org/records/11560951) (cc-by-4.0, no files listed via API). I did not open them, so contents (per-night vs summary) are unknown. The first appears to be pre/post intervention summaries.

### Inferences
- For adolescents/students, plan to synthesize irregular schedules or apply for access (outside scope).

### Gaps
- Per-night content of those Zenodo records is unchecked.

## Do any open datasets include measured DLMO alongside sleep timing?

### Takeaway
I found none that pair DLMO with per-night sleep timing and are verified downloadable. Closest: DLMO hockey-stick resampling outputs.

### Cited Findings
- [Zenodo 18371010 (dlmoR)](https://zenodo.org/records/18371010), CC BY 4.0, holds simulation outputs (files 0.2 to 4.5 GB each, e.g. Blume_resampling_analysis.zip) derived from melatonin time series from Blume et al. 2024 and Heinrichs and Spitschan 2025 (the origin studies). These are DLMO algorithm outputs and melatonin time series, not sleep diaries; whether per-person sleep timing is included is not verified. Analysis code: https://github.com/tscnlab/ThaljiEtAl_JBiolRhythms_2026 (from the record text; not fetched).
- [Zenodo 21745838](https://zenodo.org/records/21745838): salivary DLMO in early ALS, one xlsx; clinical population, not sleep-timing.
- MMASH melatonin is only two non-DLMO time points (see above).
- A figshare project, [MyNon24Sleep v2](https://figshare.com/projects/MyNon24Sleep_v2/142817), is a single-subject non-24 dataset with sleep diary and light sensor; DLMO not mentioned in the result; license has a separate dual-license declaration (check before use). Not fetched.

### Inferences
- Realistic plan: validate the DLMO-from-sleep-timing step against published phase relations (DLMO is typically about 2 to 3 h before habitual sleep onset; this is general knowledge, not sourced here) rather than a paired open dataset.

### Gaps
- No search of Dryad, OSF or Mendeley Data was done with fetches (only general web search). A paired open DLMO plus actigraphy dataset may exist in those.
