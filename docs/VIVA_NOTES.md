# CardioScan — Viva Notes (Hinglish)

Ye notes padh ke yaad kar lo. Har member ko **poora project** samjhana aana chahiye (marks individual hain).

---

## 1. Project 30 second mein
"CardioScan ek web app hai jo ECG heartbeat ko 5 classes mein classify karti hai: Normal, Supraventricular, Ventricular, Fusion, Unknown.
Frontend **Next.js** mein hai, backend **FastAPI** mein, data **MongoDB** mein, aur model **Random Forest** hai. Login **JWT** se hota hai, aur user/admin roles hain."

```
Browser (Next.js)  --JWT-->  FastAPI  --> Random Forest (memory mein, startup pe load)
                                   \--> MongoDB: users, predictions, model_metrics
```

---

## 2. ML pipeline (5 stages) — `backend/pipeline/`

| Stage | File | Ek line mein | Kyun? |
|---|---|---|---|
| 1 Gather | `gather.py` | Kaggle CSV padhi, har row **Pydantic** (`RawBeat`) se check ki, galat rows reject + log | Kharab data model tak na pahunche |
| 2 Clean | `clean.py` | types/clip, missing, duplicates, flat-line, IQR outliers | Saaf data = behtar model |
| 3 Features | `features.py` | band means + beat stats + StandardScaler, **sirf train pe fit** | Test ka data leak na ho |
| 4 Model | `model.py` | Random Forest, 100 trees, balanced class weights | Simple, explain karna aasaan |
| 5 Evaluate | `evaluate.py` | accuracy, precision, recall, F1, confusion matrix, ROC **test set pe** | Honest performance |

**Cleaning ke sawal**
- *Missing values ka kya kiya?* 20% se zyada missing wali row hata di; baaki 0 se fill kiye (ECG beat ke end mein zero-padding hoti hai, to 0 = "signal nahi").
- *Outliers kaise?* IQR (k=3) beat ki **energy** pe, sirf **Normal class** mein aur sirf **train set** mein. Rare arrhythmia beats "ajeeb" dikhte hain, unhe hatane se hum wahi cheez delete kar dete jo detect karni hai. Test set ko kabhi nahi chhua, warna test aasaan ho jata.
- *Duplicates?* Exact duplicate rows hata di taaki model ratta na maare.

**Features ke sawal** (3 transformations)
1. `BandMeans`: beat ko 23 bands (~64 ms) mein baanta, har band ka average (+23 features).
2. `BeatStats`: mean, std, max, min, R-peak position, energy, total variation (+7).
3. `StandardScaler`: sab features mean 0, std 1.
- *Data leakage kya hai?* Agar scaler test data dekh le to test ki information training mein aa jati hai. Isliye `fit` sirf train pe, test pe sirf `transform`.
- *Random Forest ko scaling chahiye?* Nahi. Humne rakhi taaki baad mein Logistic Regression/SVM lagana aasaan ho. (Honest jawab!)
- *Same transformation inference pe kaise?* Fitted pipeline `features.joblib` mein save hai; API wahi load karti hai.

**Model ke sawal**
- *Random Forest kya hai?* Bahut saare decision trees, har ek apna vote deta hai; jis class ko zyada vote, wahi prediction. Vote ka fraction = "confidence" (ye medically calibrated probability nahi hai).
- *`class_weight="balanced_subsample"` kyun?* 83% beats Normal hain; bina iske model sab ko Normal bol deta aur 83% accuracy mil jati.
- *Deep learning kyun nahi?* Same pipeline, bahut simple train/explain; is dataset pe achha kaam karta hai.

**Evaluation ke sawal**
- *Accuracy kaafi kyun nahi?* Imbalanced data: hamesha "Normal" bolne se bhi ~83% aata hai. Isliye **macro F1** (har class barabar) aur per-class **recall** dekhte hain.
- *Precision/Recall/F1?* Precision = jab model bole "ye V hai" to kitni baar sahi. Recall = asli V beats mein se kitne mile. F1 = dono ka balance.
- *Confusion matrix?* Rows = asli class, columns = predicted class. Diagonal = sahi, baaki galtiyan.
- *ROC/AUC?* Har class ke liye (one-vs-rest) true-positive-rate vs false-positive-rate. AUC 1.0 = perfect, 0.5 = coin flip.
- *Test set kya hai?* Kaggle ka official split: 87,554 train / 21,892 test (80/20). Test beats training mein kabhi nahi dikhe.

---

## 3. Backend (FastAPI) — `backend/app/`

- **Model ek baar load**: `main.py` ka `lifespan` startup pe model + features RAM (`ml_state.py`) mein load karta hai. Har request pe load karna slow hota.
- **`/register`**: Pydantic validation (email, password: 8+ chars, upper, lower, digit), unique email (MongoDB unique index → duplicate pe 409), password **bcrypt** se hash.
- **bcrypt kyun?** Slow hash + har password ka random **salt**; same password ke alag hash. SHA256 jaisa fast hash brute-force ke liye kamzor hai.
- **`/token`**: `OAuth2PasswordRequestForm` (username = email). Sahi hone pe **JWT** milta hai: `sub` (user id), `role`, `exp` (30 min).
- **JWT kya hai?** Teen hisse: header.payload.signature. Signature `JWT_SECRET` se bante hain; server verify karta hai, isliye token badla nahi ja sakta. Payload encrypted nahi hota, sirf signed.
- **`get_current_user`** (Dependency Injection, `Depends`): token decode → user DB se load. Token missing/galat/expired → **401**.
- **RBAC**: `require_admin` dependency. Valid user par admin nahi → **403**. (401 = "tum kaun ho?", 403 = "tumhe ijazat nahi".)
- **Failed login** hamesha same message: "Incorrect email or password" (batata nahi ki email exist karti hai ya nahi).
- **CORS**: sirf `FRONTEND_ORIGIN` browser se API call kar sakta hai.
- **Secrets**: `.env` mein, `.gitignore` mein; repo mein sirf `.env.example`.
- **CRUD**: `/admin/users` (POST create, GET list/one, PUT update, DELETE). Query params: `skip`, `limit`, `role`. Path param: `{user_id}`.
- **Custom exception handlers**: `ModelNotReadyError` → 503, `BeatFormatError` → 422, validation errors mein password wapas nahi bhejte.
- **Predictions save**: har request ek document: user, input, output, model_version, timestamp (`predictions` collection).
- **Metrics MongoDB mein**: `model_metrics` collection, model version + timestamp ke saath; `/metrics` dashboard ke charts ko data deta hai.

---

## 4. Frontend (Next.js) — `frontend/`

**Rendering strategies (report mein justify karo):**
- **SSG** (build time pe ek baar HTML ban jata hai): landing `/`, model docs `/model` — public, kam badalne wala, sabse fast, SEO achha.
- **ISR** (static + har 60 sec mein background refresh): `/leaderboard` — public hai par naya model train hone pe badalta hai; poora site dobara build nahi karna padta. Code: `export const revalidate = 60`.
- **CSR** (browser mein render): login, register, dashboard, metrics, history, admin — form wale ya user-specific data wale, JWT chahiye, SEO ki zaroorat nahi.
- **SSR** (har request pe server pe render): humne use nahi kiya; kab use hota? Jab data har request pe badalta ho aur SEO bhi chahiye.
- **Server vs Client Component**: default server component; `"use client"` sirf wahan jahan `useState`/`useEffect`/browser API chahiye (Navbar, forms, charts).

**Hooks / components**
- Custom hooks: `useAuth` (login state + login/logout, Context se), `useFetch` (API call + loading/error/data).
- `useState` = component ki state. `useEffect` = side effects (API call, event listener) + cleanup.
- Reusable components: Navbar, FormInput, Loader, ErrorAlert, EmptyState, ChartCard, RocChart, MetricsBarChart, ConfusionMatrix, UploadPanel, BeatInspector...
- **Controlled form**: input ki value React state se aati hai (`value` + `onChange`); validation `lib/validators.js` mein.
- **Lists mein `key`**: React ko pata chale kaunsi item badli (e.g. `key={u.id}`), warna galat re-render.
- **Protected routes**: `RequireAuth` — token nahi to `/login?next=...`; login ke baad wapas wahi page.
- **Charts**: Recharts; data **live API** (`GET /metrics`) se aata hai, hard-coded nahi.
- **Token localStorage mein** — simple, par XSS ka risk; behtar = httpOnly cookie (limitation honestly bolo).

---

## 5. Aksar poochhe jane wale sawal (jaldi jawab)

1. **Project mein tumhara hissa?** — apna hissa clearly bolo, par baaki bhi samjho.
2. **Model kitna accurate hai?** — apne final numbers batao (accuracy + macro F1) **aur** bolo ki rare classes (S, F) mushkil hain.
3. **Overfitting?** — train aur test performance ka bada gap. Hum test set alag rakhte hain, aur Random Forest mein `min_samples_leaf=2`.
4. **Imbalance kaise handle kiya?** — `class_weight`, aur macro F1 / per-class recall se evaluate.
5. **Agar model train nahi hua to?** — API 503 deti hai "Model not trained yet".
6. **Admin retrain kaise kare?** — Admin page → Model → Retrain (background mein pipeline chalti hai).
7. **MongoDB kyun?** — flexible documents (prediction ke andar list of beats/outputs), simple Python driver.
8. **Pydantic kyun?** — automatic validation + clear error messages + type-safe schemas.
9. **Ye code kisne likha?** — Honestly batao: AI assistant (Claude) ki madad se, report mein acknowledge kiya hai, aur tum sab samajhte ho. "Copied or unexplained code scores zero" — isliye har file ek baar padh lo.

## 6. Demo ka order (5 minute)
1. Landing → Model page (SSG) → Leaderboard (ISR).
2. Register (validation errors dikhao) → login.
3. Dashboard: random beat load → Analyze → probabilities, waveform, "model kahan dekh raha hai".
4. File upload (`samples.csv` jaisi) → batch summary + confusion matrix.
5. Metrics page: 3 charts. History page.
6. Logout → `/metrics` kholo → login pe redirect (protected route).
7. Admin login → users CRUD → logs → model reload.
8. Swagger (`/docs`) mein `/predict` bina token ke → 401 dikhao.

## 7. Files jo zaroor padh lo
`pipeline/clean.py`, `pipeline/features.py`, `pipeline/evaluate.py`, `app/security.py`, `app/deps.py`, `app/routes/auth.py`,
`frontend/hooks/useAuth.jsx`, `frontend/components/RequireAuth.jsx`, `frontend/app/leaderboard/page.jsx`.
