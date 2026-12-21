---
name: cfd-uq-hemolysis
description: >-
  Domain rigor checklist and writing standards for English SCI papers involving
  CFD, statistics, uncertainty quantification (UQ / GUM / ASME V&V 20), and
  hemolysis or catheter blood pump testing (ASTM F1841, power-law models). Use
  when checking methods, drafting technical sections, or auditing a manuscript
  for domain-knowledge flaws.
---

# CFD, UQ & Catheter Pump Hemolysis Domain Standards

Apply these domain constraints when verifying calculations, drafting `Methods/Results/Discussion`, or performing a red-team knowledge audit.

## 1. CFD Physics & Numerical Setup
- **Governing assumptions**: Explicitly justify steady vs transient (MRF vs sliding mesh / overset for rotating catheter pumps), laminar vs RANS/LES/SAS/DES, and incompressible Newtonian vs non-Newtonian blood rheology (e.g., Carreau–Yasuda, Cross, Casson) including shear-rate range justification.
- **Mesh & wall resolution**: Report total cell count, mesh topology, prism layers, near-wall $y^+$ statistics in critical zones (impeller blades, blade-tip gap, bearings, diffuser, housing walls), and Grid Convergence Index (GCI) with refinement ratio $r$, observed order $p$, and Richardson extrapolation assumptions.
- **Turbulent stress caution**: Flag uncritical use of Reynolds shear stress (RSS) in power-law hemolysis models — viscous vs turbulent stress contributions and numerical overestimation risk must be explicitly discussed.
- **Boundary & operating conditions**: State flow rate ($Q$), pressure head ($\Delta P$), rotational speed (RPM), fluid density/viscosity, hematocrit, temperature, inlet velocity/turbulence profile, and outlet pressure condition.

## 2. Verification, Validation & Uncertainty Quantification (V&V / UQ)
- **Do not conflate error types**: Clearly separate numerical discretization/iterative error ($u_{\text{num}}$), input parameter uncertainty ($u_{\text{input}}$), experimental uncertainty ($u_D$), and model-form uncertainty.
- **ASME V&V 20 framing**: Where experimental validation data exist, report comparison error $E = S - D$, validation uncertainty $u_{\text{val}} = \sqrt{u_{\text{num}}^2 + u_{\text{input}}^2 + u_D^2}$, and judge validation strictly against $|E|$ vs $u_{\text{val}}$ (never claim "excellent agreement" solely from qualitative plots).
- **GUM & statistical rigor**: Distinguish Type A (statistical) vs Type B (non-statistical) uncertainty sources; justify input probability distributions and correlation/independence assumptions; report expanded uncertainty ($U = k u_c$) with coverage factor $k$.
- **Propagation & sensitivity**: Document sampling/surrogate method (Monte Carlo, LHS, PCE, Kriging/GP, Bayesian MCMC), sample size/convergence criteria, surrogate cross-validation error (LOO/RMSE/$R^2$), and global sensitivity indices (e.g., Sobol first-order/total-effect) if claimed.
- **Bayesian UQ (if used)**: Report priors, likelihood, posterior predictive checks, $\hat{R}$, ESS, and divergent transitions.
- **Claim discipline**: Never claim "Device/Design A outperforms B" if their 95% confidence/prediction intervals substantially overlap, unless quantified probabilistically (e.g., $P(\text{NIH}_A < \text{NIH}_B)$).

## 3. Hemolysis Testing & Blood Damage Modeling
- **ASTM F1841 experimental reporting**: Flow loop configuration, priming volume, pump operating point, sampling intervals, blood species & donor count/pooling, anticoagulant, hematocrit (Hct), baseline free hemoglobin ($\text{pfHb}_0$), temperature, control loop (static/sham control if used), and exact formula used for **NIH** / **MIH** / **DI**.
- **Biological variability**: Explicitly separate inter-donor blood fragility variance from measurement repeatability and CFD-predicted variance.
- **Power-law model validity**: State exact scalar stress definition (e.g., Bludszuweit, viscous, energy dissipation rate) and empirical coefficients $(C, \alpha, \beta)$ with citation. Flag extrapolation beyond the shear-stress/exposure-time range where coefficients were calibrated.
- **Eulerian vs Lagrangian caveats**: Acknowledge residence-time/exposure-time distortion, recirculation, singular shear spikes near blade tips/bearings/shrouds, and linearization assumptions (e.g., $DI^{1/\beta}$).
- **Benchmarks**: When discussing validation credibility, consider comparing against established public benchmarks (e.g., FDA centrifugal blood pump / nozzle round-robin datasets) where applicable and actually cited in `references.bib`.

## 4. Red-Line Failure Modes (Auto-Flag as Major or Fatal)
- Missing mesh/grid independence study for quantitative shear or hemolysis predictions.
- Unvalidated CFD claiming quantitative (absolute) hemolysis accuracy without calibration or experimental uncertainty bounds.
- Confusing correlation or sensitivity with physical causation, or failing to separate **direct vs total effects** and label **mediators** (e.g., outflow split ratio, residence time).
- Calling an **identity regression** (e.g., regressing output against Hagen–Poiseuille law) "validation" — it is only a **`sanity check`**.
- Calling **variance decomposition without ground truth** "uncertainty", "accuracy", or "signal" — call it **`dispersion`**.
- Empirical scaling laws presented without **dimensional analysis** (e.g., $Re \propto Q/(\mu D)$) and statistical power.
- Reporting means without SD/CI/sample size, using parametric tests without assumption checks, or claiming "no difference / equivalent" from $p > 0.05$ without **TOST** and justified equivalence bounds.
- Mixing $p$-values across different model specifications (e.g., random-intercept vs random-slope), reporting $p < 10^{-20}$ when **clusters $< 30$** (cap at `p < 0.001` with effect size and CI), or exceeding **bootstrap $p$-value resolution** (e.g., $B = 1000 \rightarrow p < 0.002$).
- Missing **step-by-step exclusion trace** reconciling `n`, cluster count, and missing observations; calling outliers `genuine` or `error` without evidence.
- Plot scale mismatching analysis scale (e.g., boxplots of log-transformed data must compute whiskers on the log scale).
- Mixing units (e.g., Pa vs dyn/cm², mL/min vs L/min, mg/dL vs g/L) without explicit conversion.
