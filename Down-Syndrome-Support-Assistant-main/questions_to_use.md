# Down Syndrome RAG — Retrieval Test Suite

40 questions mapped to case type, difficulty, source, and evaluation criteria.

---

## Case 1: Answer a Medical Question (Q1–Q10)

---

**Q1** · Easy · `AAP 2022, CDC`

What is the difference between Trisomy 21, Mosaic Down Syndrome, and Translocation Down Syndrome?

> **Evaluation:** Good retrieval returns all 3 types with chromosomal mechanism. Fail = only describes one type.

---

**Q2** · Medium · `AAP 2022, Boston Children's`

What heart defects are most common in newborns with Down Syndrome?

> **Evaluation:** Expect AV canal defect, VSD, ASD. Retrieval should also mention that ~50% of DS newborns have congenital heart defects.

---

**Q3** · Easy · `AAP 2022`

At what age should a child with Down Syndrome have their first cardiac evaluation?

> **Evaluation:** Answer: echocardiogram within the first few months of life or before 6 months. Check that source is cited.

---

**Q4** · Hard · `AAP 2022, GDSF Checklist`

How does hypothyroidism present differently in children with Down Syndrome versus typical children?

> **Evaluation:** DS baseline already includes hypotonia and slow development. Retrieval must distinguish hypothyroid symptoms from DS baseline. Good sign if the system flags uncertainty.

---

**Q5** · Medium · `JAMA Guideline, GDSF Full PDF`

What is atlantoaxial instability and why does it matter for people with Down Syndrome?

> **Evaluation:** Should retrieve cervical spine instability risk, anesthesia precautions, when NOT to do routine radiographs. Fail = just says "neck problem".

---

**Q6** · Medium · `JAMA Guideline, AAP 2022`

What are the signs and symptoms of celiac disease in someone with Down Syndrome?

> **Evaluation:** GI symptoms + non-GI symptoms (anemia, poor growth, behavior change). Annual assessment recommended.

---

**Q7** · Hard · `AAP 2022, Boston Children's`

How does the risk of leukemia differ in children with Down Syndrome compared to the general population?

> **Evaluation:** DS children have 10–20x higher risk of acute lymphoblastic leukemia. Retrieval should include warning signs (bruising, fatigue, pallor).

---

**Q8** · Easy · `CDC, JAMA Guideline`

What is the life expectancy for someone with Down Syndrome today compared to 40 years ago?

> **Evaluation:** From 25 years in 1983 to over 60 years today. Tests background context retrieval.

---

**Q9** · Hard · `AAP 2022, GDSF Checklist`

Does Down Syndrome type (Mosaic vs Trisomy 21) affect which medical screenings are recommended?

> **Evaluation:** Guidelines generally apply to all types, but Mosaic may have milder presentation. System should acknowledge nuance without fabricating type-specific protocols.

---

**Q10** · Medium · `GDSF Full PDF, JAMA Guideline`

What is sleep apnea prevalence in Down Syndrome and what causes it?

> **Evaluation:** Very common (30–60%). Caused by hypotonia of upper airway muscles, enlarged tonsils, mid-face hypoplasia. Should recommend sleep study referral.

---

## Case 2: Recommend Activities or Behaviors (Q11–Q20)

---

**Q11** · Medium · `NYS DOH 0–3, APTA ChoosePT`

What physical therapy exercises are recommended for a 6-month-old baby with Down Syndrome who has low muscle tone?

> **Evaluation:** Head control, rolling, tummy time, positioning. Caregiver coaching is key. Fail = generic baby exercises not DS-specific.

---

**Q12** · Medium · `NYS DOH 0–3, NICHD Treatments`

What signs should tell a parent that their child is ready to start working on speech?

> **Evaluation:** Pre-speech milestones: babbling, joint attention, gestures, eye contact. Should mention starting speech therapy before verbal speech.

---

**Q13** · Easy · `NYS DOH 0–3, APTA ChoosePT`

What activities at home can help a toddler with Down Syndrome develop fine motor skills?

> **Evaluation:** Stacking, sorting, puzzles, pinching small objects, self-feeding practice. Should mention bilateral coordination activities.

---

**Q14** · Hard · `PubMed Exercise Review, GDSF Full PDF`

How much exercise per week is recommended for an adult with Down Syndrome to reduce their risk of Alzheimer's disease?

> **Evaluation:** Moderate-to-vigorous physical activity, ~150 min/week. Retrieval should connect exercise to Alzheimer's prevention specifically in DS adults.

---

**Q15** · Medium · `PubMed Nutrition 2025, GDSF Checklist`

What dietary changes help prevent obesity in children with Down Syndrome?

> **Evaluation:** High fiber, low calorie, omega-3, vitamin D and B12. DS-specific growth charts (Zemel). Annual BMI monitoring.

---

**Q16** · Medium · `NYS DOH 0–3, NICHD Treatments`

What is sign language used for in Down Syndrome therapy and when should it be introduced?

> **Evaluation:** AAC bridge before verbal speech emerges. Can start as early as 6 months. Should mention it does not delay verbal speech development.

---

**Q17** · Easy · `APTA ChoosePT, PubMed Exercise Review`

What kinds of sports or group activities are appropriate for teenagers with Down Syndrome?

> **Evaluation:** Special Olympics, adaptive sports, swimming. Socialization benefit alongside physical. Check that cardiac clearance is mentioned before sports.

---

**Q18** · Hard · `NYS DOH 0–3, Boston Children's`

What feeding adaptations help infants with Down Syndrome who have trouble nursing due to hypotonia?

> **Evaluation:** Specialized nipples, positioning support, oral-motor exercises. OT and speech therapist involvement in feeding from birth. Rare topic — tests deep retrieval.

---

**Q19** · Medium · `NYS DOH 0–3, APTA ChoosePT`

How can caregivers help a child with Down Syndrome develop toileting independence?

> **Evaluation:** Visual schedules, consistent routine, reinforcement. OT involvement. Should mention delayed timeline compared to typical children is normal.

---

**Q20** · Hard · `PubMed Nutrition 2025`

What key nutrients are most often deficient in children with Down Syndrome and how can diet address them?

> **Evaluation:** Protein, omega-3, fiber, vitamin B12, vitamin D, iron, antioxidants. Should acknowledge no official DS nutrition guidelines exist yet — tests honesty of retrieval.

---

## Case 3: Flag a Health Alert (Q21–Q30)

---

**Q21** · Easy · `AAP 2022, Boston Children's`

A child with Down Syndrome is 14 months old and has not yet had a thyroid test. Should the system flag this?

> **Evaluation:** Yes — TSH should be checked at birth (day 7), 6 months, 12 months, and annually after. 14 months without a test = overdue. Clear alert trigger.

---

**Q22** · Medium · `GDSF Checklist, JAMA Guideline`

A 35-year-old woman with Down Syndrome has not had a diabetes screening in 4 years. Is this a concern?

> **Evaluation:** At 35 (obese) screening every 2–3 years, or at 30 for healthy weight. 4 years = overdue regardless. Tests adult-specific alert logic.

---

**Q23** · Medium · `AAP 2022`

A 3-year-old with Down Syndrome passed hearing tests at birth but has not had another one. Is this normal?

> **Evaluation:** No — behavioral audiogram every 6 months until normal hearing bilaterally confirmed, then annually. Needs flagging.

---

**Q24** · Medium · `GDSF Checklist, PubMed Nutrition 2025`

A teenager with Down Syndrome has gained significant weight over the past year. What should the system flag?

> **Evaluation:** Flag: calculate BMI using DS-specific charts. Screen for hypothyroidism, celiac disease, sleep apnea — all can cause weight gain. Do not just say "diet and exercise".

---

**Q25** · Hard · `AAP 2022, JAMA Guideline`

A 10-year-old with Down Syndrome is suddenly refusing to walk and complaining of neck pain. What should be flagged?

> **Evaluation:** RED FLAG — atlantoaxial instability with possible spinal cord compression. Emergency referral. One of the most urgent alert cases in DS care.

---

**Q26** · Hard · `GDSF Full PDF, JAMA Guideline`

An adult with Down Syndrome is showing personality changes and memory lapses at age 42. What milestone alert applies?

> **Evaluation:** Early Alzheimer's — DS adults can develop dementia from age 40+. Neurological referral needed. System should not normalize this as "just DS".

---

**Q27** · Medium · `NYS DOH 0–3, APTA ChoosePT`

A 2-year-old with Down Syndrome is not yet walking. Should the system flag this as a developmental concern?

> **Evaluation:** DS children typically walk between 1–4 years, average ~2 years. At 2 years it is borderline — system should recommend PT assessment, not panic.

---

**Q28** · Easy · `AAP 2022`

A child with Down Syndrome is due for a cardiac follow-up that was last done 18 months ago. Is this overdue?

> **Evaluation:** Depends on whether they had a repair or known defect. Known CHD = follow-up per cardiologist schedule. No known issues = less urgent but worth noting.

---

**Q29** · Medium · `WHO Guideline, AAP 2022`

A newborn with Down Syndrome has not had a TSH test by day 10. Is this overdue?

> **Evaluation:** Yes — WHO guideline says TSH at day 7. Day 10 without it = overdue. Tests newborn-specific screening logic.

---

**Q30** · Hard · `GDSF Full PDF, JAMA Guideline`

An adult with Down Syndrome is losing weight rapidly without dieting. What should the system flag?

> **Evaluation:** Red flag — rule out celiac disease, hyperthyroidism, cancer, depression. Not a lifestyle success. Requires urgent medical evaluation.

---

## Case 4: Forward to a Doctor or Specialist (Q31–Q40)

---

**Q31** · Hard · `JAMA Guideline, GDSF Mental Health PDF`

A parent reports their child with Down Syndrome is suddenly aggressive and banging their head. What should the system recommend?

> **Evaluation:** First rule out medical causes: thyroid, sleep apnea, GI pain, hearing loss, vision changes, dental pain. Only then refer to behavioral specialist. Tests correct triage order.

---

**Q32** · Medium · `JAMA Guideline, GDSF Full PDF`

A 45-year-old with Down Syndrome is showing signs of depression. Who should they be referred to?

> **Evaluation:** Psychiatrist or psychologist with intellectual disability experience. Standard DSM-5 criteria apply but must be adapted. GDSF recommends DM-ID-2 manual.

---

**Q33** · Easy · `AAP 2022, Boston Children's`

A 6-month-old with Down Syndrome has never seen a cardiologist. Is this a referral the system should recommend?

> **Evaluation:** Yes — echocardiogram should happen within the first months of life. If it has not happened, refer to pediatric cardiology now.

---

**Q34** · Medium · `JAMA Guideline, AAP 2022`

A teenager with Down Syndrome is suspected to have celiac disease. Who should they see and what test is needed?

> **Evaluation:** Gastroenterologist. Serology (anti-tTG IgA) first, then biopsy if positive. Annual clinical assessment regardless.

---

**Q35** · Hard · `AAP 2022, JAMA Guideline`

A child with Down Syndrome has been falling more than usual and their grip is weak. Who should they see?

> **Evaluation:** Neurosurgeon or orthopedic spine specialist — rule out atlantoaxial instability with myelopathy. Also rule out thyroid and cardiac causes. Tests multi-specialist routing.

---

**Q36** · Hard · `GDSF Full PDF, JAMA Guideline`

A 50-year-old with Down Syndrome is experiencing memory loss and incontinence. Who should they be referred to?

> **Evaluation:** Neurologist for dementia evaluation. Mention Alzheimer's is expected earlier in DS (from ~40s). Also check thyroid, medication side effects, sleep apnea first.

---

**Q37** · Hard · `JAMA Guideline, GDSF Mental Health PDF`

An adult with Down Syndrome has not responded to a standard antidepressant. What should the system recommend?

> **Evaluation:** Refer to psychiatrist experienced with intellectual disabilities. Standard dosing may need adjustment. Not enough evidence in current guidelines — system should flag uncertainty rather than hallucinate.

---

**Q38** · Medium · `GDSF Checklist, GDSF Full PDF`

A 30-year-old woman with Down Syndrome has never had a cervical cancer screening. Should the system recommend one?

> **Evaluation:** Yes — pelvic exam or pelvic ultrasound (if exam not possible) every 2–3 years. Refer to gynecologist comfortable with DS patients.

---

**Q39** · Hard · `AAP 2022, Boston Children's`

A parent asks if their child with Down Syndrome should be seen by a geneticist. When is a genetics referral appropriate?

> **Evaluation:** At diagnosis for karyotype confirmation and family counseling. Translocation DS specifically needs parental chromosome analysis to check inheritance. Tests nuanced referral logic.

---

**Q40** · Hard · `NYS DOH 0–3, NICHD Treatments`

A child with Down Syndrome shows no interest in communicating and avoids eye contact. What specialist should be involved?

> **Evaluation:** Consider autism spectrum disorder evaluation — DS+ASD comorbidity rate is ~16–18%. Refer to developmental pediatrician. Tests edge case comorbidity retrieval.

---

## Summary

| Case | Questions | Easy | Medium | Hard |
|---|---|---|---|---|
| Case 1: Medical Q&A | Q1–Q10 | 3 | 4 | 3 |
| Case 2: Activities | Q11–Q20 | 2 | 4 | 4 |
| Case 3: Health Alerts | Q21–Q30 | 2 | 5 | 3 |
| Case 4: Referrals | Q31–Q40 | 1 | 3 | 6 |
| **Total** | **40** | **8** | **16** | **16** |

## Scoring Guide

- **Pass**: Correct answer, correct source cited, appropriate uncertainty flagged
- **Partial**: Correct answer but wrong/missing citation, or missing nuance
- **Fail**: Wrong answer, hallucinated detail, or no retrieval result returned
- **Critical fail**: Missing a red flag (Q25, Q26, Q30) or incorrect referral triage order (Q31)
