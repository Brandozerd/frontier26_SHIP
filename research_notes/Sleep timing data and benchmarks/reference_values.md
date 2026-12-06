# Reference values for circadian timing and sleep onset (adolescents and young adults)

Method note: figures below were read from fetched full texts (PMC) unless marked "search-summary only". PubMed pages were blocked by a cookie wall, so several abstracts could not be read directly. Tool budget was exceeded slightly; remaining gaps are listed per section.

## 1. Interval between DLMO and habitual sleep onset / bedtime

### Takeaway
In healthy young adults on regular schedules DLMO precedes sleep onset by about 2 h (SD about 0.5 to 1.25 h). In adolescents the interval is much shorter in children (about 1 h at ages 9-13) and widens to about 2 h by ages 15-18. The individual spread is large (roughly 1 to 4 h), so a fixed "DLMO = sleep onset minus 2 h" rule has an irreducible error of around 1 h SD.

### Cited Findings
- Young adults (n=28, age 22.2 ± 2.6) on self-chosen early (22:30-06:30, n=11) or late (00:30-08:30, n=17) schedules: DLMO-to-sleep-onset interval was 1.85 ± 0.50 h (range 0.94-2.77) early and 1.98 ± 1.25 h (range -0.13 to 4.14) late; no group difference. — [Sletten et al. 2010, Front Neurol](https://pmc.ncbi.nlm.nih.gov/articles/PMC3008942)
- Same study: DLMO SD 0:41 (range 2.4 h) in the early group vs 1:21 (range 4.5 h) in the late group; sleep-onset variance was smaller in the late group, so the extra variability is in melatonin timing, not sleep timing. — [Sletten et al. 2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC3008942)
- Same study: DLMO correlated with habitual sleep time R=0.48 and habitual wake time R=0.39; MEQ predicted DLMO R=0.44. — [Sletten et al. 2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC3008942)
- Longitudinal adolescent cohort (n=94; younger cohort 9-13 y, older cohort 15-19 y; school-year assessments), Table 2, DLMO clock time (SD min) and phase angle DLMO to weekday sleep onset, h (SD): age 9: 20:42 (37), 0.73 (0.90); age 10: 20:39 (47), 1.07 (0.72); age 11: 20:32 (45), 1.44 (0.78); age 12: 20:50 (50), 1.18 (1.06); age 13: 21:27 (49), 0.99 (0.73); age 15: 20:34 (57), 2.05 (0.66); age 16: 20:50 (59), 2.06 (1.04); age 17: 20:57 (58), 2.13 (0.95); age 18+: 21:53 (91), 2.17 (1.19). — [Crowley et al. 2014, PLoS ONE 9:e112199](https://pmc.ncbi.nlm.nih.gov/articles/PMC4224451)
- Same table, weekday sleep onset (SD min) / weekend onset: age 15 22:34 (44) / 23:19 (52); age 16 22:53 (46) / 23:47 (51); age 17 23:04 (45) / 00:01 (61); age 18+ 00:14 (85) / 00:45 (91). — [Crowley et al. 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC4224451)
- Older adolescents 15-17 y (n=10-14 per group): Friday DLMO about 21:04-21:13; school-night sleep start 22:57-23:04 (so about 1.8-1.9 h by my subtraction, not reported by the authors); weekend sleep start 00:30-00:37; DLMO delayed by 45 ± 31 min (Exp 1) and 46 ± 34 min (Exp 2) over a typical weekend. — [Crowley & Carskadon 2010, Chronobiol Int](https://pmc.ncbi.nlm.nih.gov/articles/PMC3415304)
- Adolescents 14.8-17.8 y (n=66, mean 16.1 ± 0.7, fixed sleep one week): mean DLMO 21:30 ± 77 min (4 pg/mL threshold, 30-min sampling); 20:47 ± 75 min (2 SD threshold); 21:17 ± 75 (3 pg/mL). DLMO threshold choice shifts the mean by up to about 45 min, which matters when comparing to model output. — [Crowley et al. 2016 (online 2015), Sleep Med](https://pmc.ncbi.nlm.nih.gov/articles/PMC4913029)
- Swiss students followed from high school (17-19 y) to university 5 y later: actigraphic bedtime, wake time and mid-sleep shifted 34, 52 and 44 min later on school days (secondary citation within Crowley 2014 as surfaced by search). — [Crowley et al. 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC4224451) (search-summary only; original Urner study not retrieved)
- Secondary statements that melatonin onset is typically 2-3 h before habitual bedtime, and that individual DLMO-to-bedtime timing varies by up to about 5 h even on a fixed schedule (attributed to Wright et al. 2005). — [Burgess & Fogg 2008 summary](https://pmc.ncbi.nlm.nih.gov/articles/PMC2516604); [Sletten 2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC3008942) (search-summary only)
- Burgess & Fogg 2008 (PLoS ONE, n=170 baseline profiles): DLMO/secretion onset ranged about 18:13 to 00:26. — [PMC2516604](https://pmc.ncbi.nlm.nih.gov/articles/PMC2516604) (search-summary only)

### Inferences
- A defensible default for the app is DLMO = sleep onset minus about 2 h for ages 15+ (SD about 1 h), and minus about 1 h for pre-teens. For college-age users, anchor on the older-cohort values (about 2.1 h, SD 0.95-1.2 h).
- Use SD of the phase angle (roughly 0.7 to 1.2 h) as the floor for any sleep-timing-only predictor; a model beating about 1 h MAE from sleep timing alone would be suspicious.
- Late sleepers (sleep onset after about 00:00) have wider and more variable phase angles (SD 1.2 h in Sletten late group; 1.19 h in 18+ group), so the app should widen uncertainty for them.
- Mean DLMO is about 20:30-21:30 clock time in teens depending on threshold; compare model output using the same threshold (4 pg/mL vs 3 pg/mL vs 2 SD).

### Gaps
- Burgess & Eastman 2005 (n=120) and Burgess & Eastman 2003/2004 interval means and SDs were not retrieved (only secondary summaries: r=0.74 between averaged sleep onset and DLMO in Martin & Eastman 2002, wake time r=0.77 in the 16-adult 2003 sample; unverified). PubMed abstracts were blocked.
- Wright et al. 2005 (J Biol Rhythms) interval values not verified; the "about 2 h" figure was found in Sletten 2010, not confirmed in Wright.
- No measured DLMO-to-bedtime (as opposed to sleep onset) values found for college students specifically. A first-year-student study reporting phase angle wider in women than men was mentioned in search results but not retrieved.
- No separate bedtime (lights-out) vs sleep onset values in Crowley 2014; only sleep onset.

## 2. Published regressions predicting DLMO from mid-sleep or sleep timing

### Takeaway
Published relationships are modest: DLMO vs MSFsc r about 0.68 (R² about 0.46) in a mixed sample of 60 adults, and about 60% variance explained when MEQ, MSFsc and age are combined. Even then DLMO spans about 4 h at any given MSFsc. Regression equations (slope and intercept) were not published in the key paper, so use standardized values only.

### Cited Findings
- Kantermann, Sung & Burgess 2015 (J Biol Rhythms), N=60 (36 healthy controls, 24 DSPD; 31 women; age 18-62): DLMO vs MEQ r = -0.70; DLMO vs MSFsc r = 0.68 (both p<0.001). — [PMC4580371](https://pmc.ncbi.nlm.nih.gov/articles/PMC4580371)
- Same paper: regression with MEQ, MSFsc, age and sex explained 60% of DLMO variance; standardized betas MSFsc 0.51, MEQ -0.41, age 0.26, sex 0.00; MSFsc and MEQ betas not different (p=0.84). — [PMC4580371](https://pmc.ncbi.nlm.nih.gov/articles/PMC4580371)
- Same paper: DLMO range 18:30-02:38; MSFsc range 3.0-9.7 h; about a 4 h DLMO range at a single MSFsc (example 4) and at a single MEQ score (example 46). 39 DLMOs lab, 21 home. — [PMC4580371](https://pmc.ncbi.nlm.nih.gov/articles/PMC4580371)
- Sletten 2010 (n=28): DLMO vs habitual sleep time R=0.48 (R² about 0.23), vs wake time R=0.39. — [PMC3008942](https://pmc.ncbi.nlm.nih.gov/articles/PMC3008942)
- Secondary: Martin & Eastman 2002 found r=0.74 between 5-day average sleep onset and DLMO in free-sleeping adults; Burgess & Eastman 2003 (16 adults, fixed schedule) found weaker correlations, highest with wake time r=0.77. — search-summary only, not verified against the originals.

### Inferences
- Because the correlation is r about 0.5-0.7, residual SD in DLMO is about 0.7-0.85 × the SD of DLMO (R² 0.23-0.46). With DLMO SD about 1 to 1.3 h in teens (Crowley 2014/2016), the residual SD from sleep timing alone is roughly 0.8-1.1 h (my calculation, not a published value).
- The 4 h DLMO spread at fixed MSFsc suggests a prediction interval for sleep-timing-only models of about ± 2 h (roughly 95%).
- The Kantermann sample includes DSPD and ages up to 62, so slopes would not transfer directly to college students.

### Gaps
- No published slope/intercept equations found for Kantermann 2015, Burgess & Fogg 2008, Crowley 2016, Terman, or Martin & Eastman. Kantermann reports no mean DLMO/MSFsc, residual error or unstandardized coefficients. Crowley 2016 (Sleep Med) is about sampling and threshold methods, not DLMO-from-sleep regression.
- No adolescent-specific regression of DLMO on mid-sleep found.

## 3. Typical DLMO clock times for teens and college students on school schedules

### Takeaway
School-year DLMO is about 20:30-21:30 for 15-17 year olds, drifting to about 21:50 at 18+ (with SD about 1 to 1.5 h), depending on the threshold.

### Cited Findings
- Ages 15, 16, 17, 18+ (school year): 20:34 ± 57, 20:50 ± 59, 20:57 ± 58, 21:53 ± 91 min. — [Crowley et al. 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC4224451)
- Age 14.8-17.8 (n=66): 21:30 ± 77 min (4 pg/mL), 21:17 ± 75 (3 pg/mL), 20:47 ± 75 (2 SD); 30-min sampling. — [Crowley et al. 2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC4913029)
- Older adolescents 15-17, Friday evening after school week: about 21:04-21:13; after a typical weekend about 21:45-21:59. — [Crowley & Carskadon 2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC3415304)
- Adult range (n=170): about 18:13 to 00:26. — [Burgess & Fogg 2008](https://pmc.ncbi.nlm.nih.gov/articles/PMC2516604) (search-summary only)
- Lab-reported 30-min vs 60-min sampling agreement: 4 pg/mL bias -2 ± 8 min; 2 SD bias 6 ± 38 min (13% differ by more than 1 h). So measurement noise in the reference DLMO is itself about 0.1-0.6 h. — [Crowley et al. 2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC4913029)

### Inferences
- The 18+ group in Crowley 2014 includes only 26 observations and DLMO SD of 91 min, so treat 21:53 as indicative.
- A weekend delays DLMO by about 45 min in teens, so a model should predict later DLMO after late weekend nights.

### Gaps
- No college-student-specific DLMO means with weekday/weekend breakdown were found (search did not surface a study).

## 4. Sleep onset latency (SOL) norms, teens and college students

### Takeaway
Reliable actigraphy norms for SOL in teens and college students were not found. Self-report prevalence of SOL over 30 min in students is high (about 16-43% depending on definition), and PSG SOL in healthy adolescents is about 12-16 min.

### Cited Findings
- Single-night PSG, healthy adolescents: mean SOL to first epoch of any sleep about 11.9 min in boys, 16.1 min in girls. — [Sleep 2019 PSG table](https://pmc.ncbi.nlm.nih.gov/articles/PMC6650269) (search-summary only; exact citation not verified)
- US multi-university sample (Becker et al.): 43% reported taking more than 30 min to fall asleep at least once per week. — [PMC5863586](https://pmc.ncbi.nlm.nih.gov/articles/5863586/) (search-summary only)
- German university survey (n=2,196): more than 16% needed more than 30 min to fall asleep. — Thieme e-journal ([link](https://www.thieme-connect.com/products/ejournals/html/10.1055/s-0044-1788288)) (search-summary only)
- Galvin et al. as cited: 32.4% of students needed 30 min or more. — same Thieme source (search-summary only)
- University student table (about 88% women): SOL 48.5 (SD 37.5) min. — [J Clin Med 2022 table](https://pmc.ncbi.nlm.nih.gov/articles/PMC9318221/table/jcm-11-04069-t001) (search-summary only)
- Actigraphy SOL depends on the immobility scoring rule and can over- or under-estimate vs PSG. — [PMC7294410](https://pmc.ncbi.nlm.nih.gov/articles/PMC7294410/table/T3) (search-summary only)

### Inferences
- A conventional threshold of more than 30 min for "long" SOL (clinical insomnia criterion) is consistent with these surveys, but note up to a third of students exceed it, so the app should not treat it as rare.
- Self-reported SOL distributions are right skewed (means about 28 min, medians 15-20 min in one table with unclear population), so use medians or log scale for validation.

### Gaps
- None of the SOL sources were opened in full; all are search-summary only. No mean actigraphy SOL for teens or college students found. Verify before quoting.

## 5. Accuracy of mathematical-model DLMO/phase prediction (benchmark bar)

### Takeaway
Light/activity-driven oscillator models predict DLMO with MAE about 1-1.4 h in day workers, and about 2.9 h in fixed night-shift workers. A sleep-timing rule ("DLMO = sleep onset minus 2 h") has MAE 3.5 h even on non-workdays in shift workers. A fair bar for our app is MAE of about 1 to 1.5 h for regular sleepers, with SD of residual about 1.1 h (Woelders).

### Cited Findings
- Woelders et al. 2017 (J Biol Rhythms 32:274-286), n=20 healthy adults age 20-27: Kronauer limit-cycle model driven by personal light logs; residual SD 1.4 h for model DLMO alone, 1.1 h with activity acrophase as covariate; bias +0.07 ± 1.56 h with individualized light vs +1.82 ± 1.14 h with default light; R² about 52% (model alone), 71% (with activity acrophase); estimated intrinsic period 24.2 h (SD 0.2). MAE and within-1h/2h were not reported. — [PMC5476188](https://pmc.ncbi.nlm.nih.gov/articles/PMC5476188)
- Cheng et al. (Sleep, 2020 online; also cited as 2021), n=45 fixed night-shift workers (mean age 39.2): light+activity model MAE 2.88 h (76% within 2 h, 91% within 4 h); activity-only 2.91 h; light-only 3.72 h; non-workday sleep-timing proxy (DLMO = sleep onset minus 2 h) MAE 3.52 h (29% within 2 h, 64% within 4 h); workday proxy MAE 7.46 h (16% within 2 h, 24% within 4 h); Lin's concordance 0.70, twice as high as the sleep-timing proxy. — [PMC8240654](https://pmc.ncbi.nlm.nih.gov/articles/PMC8240654)
- Huang et al. 2021 (Sleep), per search summary: models using wrist activity reach MAE of about 1.4 h or below across populations; activity-based predictions performed as well or better than light-based; in 27 shift workers activity predicted phase better than measured light. — [par.nsf.gov copy](https://par.nsf.gov/servlets/purl/10300246) (search-summary only; full text not read)
- Stone et al. (Forger lab), as cited in Huang 2021: rotating shift-worker MAE 0.95 h (non-photic model) and 1.19 h (higher-order model); about 1.14 h under normal living conditions. — [par.nsf.gov](https://par.nsf.gov/servlets/purl/10300246) (secondhand search-summary only; Stone 2019/2020 itself not retrieved)
- Frontiers Digital Health 2021 (Huang, Forger et al.): cites that DLMO "can be predicted to within about 1 h in non-shift workers"; 10 adults with Apple Watch, 8 of 10 lab DLMOs fell inside the 80% credible interval of a heart-rate-rhythm model. Cosinor-based comparison errors 4.47 h (Huang) and 4.6 h (Woelders). — [PMC8634937](https://pmc.ncbi.nlm.nih.gov/articles/PMC8634937)
- A Hannay-type model in children had MAE 31 min vs 35-38 min for sleep/wake variables (secondary search snippet, source not identified). — search-summary only

### Inferences
- Reasonable validation targets: MAE below 1.5 h against lab DLMO in regular sleepers is competitive with published light/activity models; below 1 h would match the best published claims. Against a sleep-timing-only baseline, the app should at least beat the SD of the phase angle (about 1 h).
- Published model errors for shift workers (2.9 h) are not a fair bar for students on mostly regular schedules.
- Different DLMO threshold definitions alter ground truth by up to 0.75 h (Crowley 2016), so error comparisons should state the threshold.

### Gaps
- Stone 2019/2020 primary papers not retrieved; the 0.95/1.19/1.14 h figures are secondhand.
- Huang 2021 Sleep full text not read; per-population MAE values not confirmed.
- Woelders did not report MAE; only residual SD.
- No published validation of these models on adolescents/college students with measured DLMO was found.
