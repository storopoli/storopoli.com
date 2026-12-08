---
title: "Unexplained Doesn't Mean Alien (Unless Your Archive Is Too Big)"
date: 2026-12-08
author: Jose Storopoli
description: "Working through Dennis Lindley's 2006 Bayesian UFO model in Turing.jl on the Pentagon's 2026 UAP data, where a large unresolved archive exposes an identifiability problem."
tags: [probability]
bib: true
published: true
---

Every few months, a government office releases a new report on Unidentified
Anomalous Phenomena (UAP), and the same argument starts all over again online.

Skeptics point to the zero in the "confirmed extraterrestrial craft" column and
call it a day. Enthusiasts point to the hundreds of unresolved sightings sitting
in the archive and argue that something extraordinary must be hiding in there.
Both sides are looking at the exact same table and walking away with opposite
conclusions.

Twenty years ago, Dennis Lindley worked through this exact standoff in Section
12.7 of *Understanding Uncertainty* (2006) [@understanding-uncertainty] using
exchangeability and a few lines of Bayes' rule. He got a surprising result:
under a simple symmetry assumption, **every unexplained sighting drops out of
the posterior**. Then he relaxed that assumption and only reported the answer,
because the calculation needed methods "more technical than can be contemplated
here".

> **Note**: I already wrote about Lindley and his 2006 *Understanding
> Uncertainty* book in 2023, check ["Lindley's paradox, or the consistency of
> Bayesian thinking"](/posts/2023-11-23-lindley_paradox.html).

Now we have Julia and `Turing.jl`, so we can show the work Lindley left off the
page. Better yet, we can run it on real numbers from the Pentagon's July
2026 UAP report, where a huge unresolved archive exposes a
partial-identifiability problem that Lindley's toy example completely hid.

## The Data: Lindley (2006) vs. AARO FY2025 (2026)

In July 2026, the Pentagon's All-domain Anomaly Resolution Office (AARO)
published its *Fiscal Year 2025 Consolidated Annual Report on Unidentified
Anomalous Phenomena* [@aaro-fy2025]. It covers 319 new reports received between
June 2, 2024 and May 30, 2025, bringing AARO's cumulative holdings to 1,870
cases.

Here is how those new reports compare with Lindley's 2006 textbook example:

| Category | Lindley (2006) | AARO FY2025 Incoming |
| :--- | :---: | :---: |
| **Natural / Prosaic** | $980$ | $114$ |
| **Doubtful / Unresolved** | $20$ | $191$ *(Active Archive)* |
| **Confirmed Non-Human** | $0$ | $0$ |

All 114 resolved incoming cases turned out to be ordinary objects: 60 balloons,
44 satellites, 4 aircraft, 2 unmanned aerial systems, 2 birds, 1 commercial
rocket launch, and 1 manned jet pack. Another 191 incoming reports went into
AARO's Active Archive because they lacked enough sensor data (the remaining
handful were referred to partners or are still open, including a notable
maritime report off the coast of Virginia).

The big difference between the two columns is the unresolved rate. In Lindley's
book, only $2\%$ of sightings were unexplained. In AARO's FY2025 intake, **more
than $60\%$** ended up unresolved. As we'll see, that single change completely
alters the posterior.

## Lindley's Generative Model

Following Lindley, treat the $n = k + r$ investigated sightings ($k$ confirmed
natural, $r$ doubtful, and $0$ confirmed alien) as exchangeable, governed by
three unknown probabilities:

- $theta in (0, 1)$: the chance that a reported sighting has a genuinely
  natural explanation.
- $alpha in (0, 1)$: the chance that a genuinely natural sighting lacks enough
  data and gets classified as **Doubtful**.
- $beta in (0, 1)$: the chance that a genuinely non-human/alien sighting gets
  classified as **Doubtful**.

Assuming a natural object is never misclassified as a confirmed alien craft
(and vice versa), there are four latent outcomes, two of which merge into the
observable **Doubtful** bucket:

| Observable Outcome | Probability | Observed Count |
| :--- | :--- | :---: |
| **Natural** | $theta (1 - alpha)$ | $k$ |
| **Doubtful** | $theta alpha + (1 - theta) beta$ | $r$ |
| **Confirmed Alien** | $(1 - theta)(1 - beta)$ | $0$ |

Given $(theta, alpha, beta)$, the $n = k + r$ cases are conditionally
independent, which gives Lindley's Equation (12.8) for the likelihood of
observing $k$ natural cases, $r$ doubtful cases, and $0$ confirmed aliens:

$$
L(theta, alpha, beta) = [theta (1 - alpha)]^k dot [theta alpha + (1 - theta) beta]^r
$$

Before doing any inference, count what the data can tell us. The three counts
sum to $n$, so they can pin down at most two numbers: the share classified
natural, $phi = theta (1 - alpha) approx k / n$, and the share confirmed alien,
$(1 - theta)(1 - beta) approx 0$. The model has three unknowns. Two equations
and three unknowns means a whole curve of $(theta, alpha, beta)$ values fits the
counts equally well, and only the prior chooses among them. The rest of this
post walks along that curve, writing $hat(phi) = k / n$ for the observed natural
share.

## Act 1: The Vanishing Archive ($alpha = beta$)

Lindley starts with the simplifying case where both misclassification rates are
equal: $alpha = beta$. That removes one unknown, leaving two equations for two
unknowns. The probability of a **Doubtful** classification collapses to

$$
theta alpha + (1 - theta) alpha = alpha
$$

which does not depend on $theta$ at all. Equation (12.8) factorizes into
Lindley's Equation (12.9):

$$
L(theta, alpha) = theta^k dot (1 - alpha)^k alpha^r
$$

If your prior opinions about the world ($theta$) and the investigative pipeline
($alpha$) are independent, so that $p(theta, alpha) = p(theta) p(alpha)$, the
posterior factorizes too:

$$
p(theta | D) prop theta^k p(theta)
$$

Under $alpha = beta$, **the $r$ unexplained sightings vanish from the posterior
for $theta$**. Whether there are 20 doubtful cases or 20,000, they only tell you
about the sensor dropout rate $alpha$, not about aliens.

With a uniform prior $theta ~ "Beta"(1, 1)$, the posterior is exact and
closed-form: $theta | D ~ "Beta"(k + 1, 1)$. Let's check both datasets in the
Julia REPL:

```julia
julia> using Distributions

julia> post_lindley = Beta(980 + 1, 1);

julia> post_aaro = Beta(114 + 1, 1);

julia> # Lower bound exceeded with 95% posterior probability
       round(quantile(post_lindley, 0.05); digits=4)
0.997

julia> round(quantile(post_aaro, 0.05); digits=4)
0.9743
```

Lindley's textbook result (that with 980 natural sightings,
$P(theta > 0.997 | D) approx 0.95$) reproduces to the third decimal place. On
AARO's 114 resolved incoming cases, we still get
$P(theta > 0.974 | D) approx 0.95$, even with 191 unresolved cases sitting in
the archive.

## Act 2: Lindley's Off-Page Calculation in `Turing.jl` ($beta > alpha$)

Lindley immediately points out the problem with Act 1: a genuinely anomalous
craft is presumably harder to confirm than a weather balloon, so we should
expect $beta > alpha$. Once $beta != alpha$, the likelihood stops factorizing,
$r$ no longer cancels out, and pencil-and-paper Bayes hits a wall.

Lindley only reports where the calculation lands: the posterior for $theta$
still concentrates near $1$, but "the concentration is rather less dramatic",
and with 980 natural and 20 doubtful cases "the effect is similar to 40 doubtful
under the assumption $alpha = beta$". Hold on to that last sentence, because we
will be able to reproduce it in one line.

In `Turing.jl`, the asymmetric model only takes a dozen lines. To keep NUTS
happy without hard rejection boundaries, we enforce $alpha < beta < 1$ smoothly
via $beta = alpha + (1 - alpha) delta$ with $delta in (0, 1)$. With uniform
priors on $alpha$ and $delta$, this puts a conditional $"Uniform"(alpha, 1)$
prior on $beta | alpha$. That induces a joint density
$p(alpha, beta) = 1 / (1 - alpha)$ on $0 < alpha < beta < 1$, which gives
slightly more weight to larger $alpha$ than a flat prior over the triangle
(where you would use $alpha ~ "Beta"(1, 2)$ instead).

```julia
julia> using Turing, Distributions, Random, FlexiChains

julia> Random.seed!(42);

julia> const LINDLEY_2006 = [980, 20, 0];

julia> const AARO_FY2025  = [114, 191, 0];

julia> @model function uap_misclassification(
           counts;
           θ_prior = Beta(1, 1),
           α_prior = Beta(1, 1),
           δ_prior = Beta(1, 1),
       )
           θ ~ θ_prior                # P(genuinely prosaic)
           α ~ α_prior                # P(doubtful | prosaic)
           δ ~ δ_prior                # excess doubtfulness for non-prosaic
           β := α + (1 - α) * δ       # guarantees α < β < 1 smoothly

           p_nat   = θ * (1 - α)
           p_doubt = θ * α + (1 - θ) * β
           p_alien = (1 - θ) * (1 - β)
           p = [p_nat, p_doubt, p_alien]

           counts ~ Multinomial(sum(counts), p; check_args=false)
       end
uap_misclassification (generic function with 2 methods)

julia> chain_lindley = sample(
           uap_misclassification(LINDLEY_2006),
           NUTS(0.99),
           MCMCThreads(),
           20_000,
           4,
       );

julia> chain_aaro = sample(
           uap_misclassification(AARO_FY2025),
           NUTS(0.99),
           MCMCThreads(),
           20_000,
           4,
       );

julia> summarystats(chain_lindley)
╭─FlexiSummary (9 statistics) ─────────────────────────────────────────────────────────────────────────────────────────╮
│   iter    collapsed                                                                                                  │
│   chain   collapsed                                                                                                  │
│ ↓ stat  = [mean, std, mcse, ess_bulk, ess_tail, rhat, q5, q50, q95]                                                  │
│                                                                                                                      │
│ Parameters (4) ── VarName                                                                                            │
│  Float64  θ, α, δ, β                                                                                                 │
│                                                                                                                      │
│ Extras (14)                                                                                                          │
│  Float64  n_steps, is_accept, acceptance_rate, log_density, hamiltonian_energy, hamiltonian_energy_error             │
│           max_hamiltonian_energy_error, tree_depth, numerical_error, step_size, nom_step_size, logprior              │
│           loglikelihood, logjoint                                                                                    │
│                                                                                                                      │
│ Summary                                                                                                              │
│  param  mean    std     mcse    ess_bulk    ess_tail    rhat    q5      q50     q95                                  │
│  θ      0.9941  0.0060  0.0001  14018.6457  21306.5448  1.0001  0.9813  0.9965  0.9998                               │
│  α      0.0162  0.0068  0.0001  16717.1368  11105.0950  1.0002  0.0034  0.0168  0.0265                               │
│  δ      0.7403  0.2587  0.0018  19468.5201  25392.8831  1.0001  0.1729  0.8406  0.9905                               │
│  β      0.7453  0.2532  0.0018  19521.6844  25497.3293  1.0001  0.1902  0.8431  0.9906                               │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯

julia> summarystats(chain_aaro)
╭─FlexiSummary (9 statistics) ─────────────────────────────────────────────────────────────────────────────────────────╮
│   iter    collapsed                                                                                                  │
│   chain   collapsed                                                                                                  │
│ ↓ stat  = [mean, std, mcse, ess_bulk, ess_tail, rhat, q5, q50, q95]                                                  │
│                                                                                                                      │
│ Parameters (4) ── VarName                                                                                            │
│  Float64  θ, α, δ, β                                                                                                 │
│                                                                                                                      │
│ Extras (14)                                                                                                          │
│  Float64  n_steps, is_accept, acceptance_rate, log_density, hamiltonian_energy, hamiltonian_energy_error             │
│           max_hamiltonian_energy_error, tree_depth, numerical_error, step_size, nom_step_size, logprior              │
│           loglikelihood, logjoint                                                                                    │
│                                                                                                                      │
│ Summary                                                                                                              │
│  param  mean    std     mcse    ess_bulk    ess_tail    rhat    q5      q50     q95                                  │
│  θ      0.8703  0.1584  0.0015  11511.6565  11413.3434  1.0002  0.5027  0.9442  0.9979                               │
│  α      0.5517  0.1239  0.0012  14541.3443  10826.3018  1.0002  0.2588  0.5949  0.6574                               │
│  δ      0.8006  0.2516  0.0020  13528.0502  21622.2185  1.0000  0.2097  0.9191  0.9977                               │
│  β      0.9233  0.0944  0.0007  14410.9053  22803.2411  1.0000  0.7048  0.9669  0.9987                               │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
```

Look at what happens to the 5th percentile of $theta$ once we drop
$alpha = beta$.

On Lindley's `[980, 20, 0]` data, the conclusion survives, but it gets weaker.
The 5th percentile moves from $0.997$ in Act 1 to $0.981$ (median $0.997$, mean
$0.994$, SD $0.006$), so the 95% upper bound on the non-prosaic share
$1 - theta$ loosens about six-fold, from $0.3\%$ to $1.9\%$. Meanwhile $alpha$
stays near $0.016$, and $beta$ is barely updated from its prior (mean $0.745$
vs. prior mean $0.75$, with a 90% interval from $0.19$ to $0.99$).

On AARO's `[114, 191, 0]` data, the posterior opens up dramatically. The 5th
percentile of $theta$ falls from $0.97$ all the way down to **$0.50$** (median
$0.94$, mean $0.87$, SD $0.16$, about 26 times wider than Lindley's). At the
same time, $alpha$ spreads down to a 5th percentile of $0.26$, and $beta$ gets
pushed hard against $1$ (median $0.97$, 95th percentile $0.999$).

To see why, look at the likelihood (its shape is also why we ask NUTS for a
high target acceptance of $0.99$: the sampler has to turn a sharp corner). The
probabilities of the two observed categories sum to

$$
p_"nat" + p_"doubt" = 1 - (1 - theta)(1 - beta)
$$

which is the probability that a case is *not* a confirmed alien. Pulling that
sum out of Equation (12.8) splits the likelihood exactly into two factors:

$$
L(theta, alpha, beta) = underbrace([1 - (1 - theta)(1 - beta)]^n, "no case is a confirmed alien") dot underbrace(q^k (1 - q)^r, "natural vs. doubtful split"), quad q = (theta (1 - alpha)) / (1 - (1 - theta)(1 - beta))
$$

The second factor is an ordinary binomial in $q$, and $alpha$ can almost always
be tuned to put $q$ at its best value $k / n$. So the first factor decides
which $(theta, beta)$ pairs survive. When $n$ is in the hundreds, any pair
where *both* $1 - theta$ and $1 - beta$ are non-trivial gets crushed
exponentially toward zero.

That first factor also tells us how much the data are worth. When
$(1 - theta)(1 - beta)$ is small,

$$
[1 - (1 - theta)(1 - beta)]^n approx e^(-n (1 - beta)(1 - theta))
$$

while Act 1's likelihood was $theta^k approx e^(-k (1 - theta))$. The
asymmetric model behaves like Act 1 with $k$ replaced by $n (1 - beta)$: every
case, resolved or not, counts as $(1 - beta)$ of a clean confirmation.

- With $alpha = beta approx 0.02$, Lindley's 1,000 cases are worth
  $1000 times 0.98 = 980$ confirmations, which is Act 1.
- With $beta = 2 alpha approx 0.04$, they are worth $960$. That matches
  Lindley's off-page sentence: 960 confirmations is what $alpha = beta$ would
  give with 40 doubtful cases instead of 20.
- With $beta = 0.9$, AARO's 305 cases are worth about $30$ confirmations. With
  $beta = 0.97$, about $9$.

(The approximation holds until $theta$ gets close to the floor $hat(phi)$ that
we meet in Act 3.)

So Lindley's number matches anomalies being about twice as likely as ordinary
objects to stay doubtful. Our flat prior lets $beta$ roam all the way up to
$1$, where the data are worth nothing, and that is why our posterior is wider
than his.

The first factor is also the second equation from the counting argument,
$(1 - theta)(1 - beta) approx 0$, and it has two solutions. Together they form
an **L-shaped ridge** in $(theta, beta)$ space:

1. **The Skeptic's Arm ($theta approx 1$):** Nearly all sightings are prosaic,
   so $alpha approx r / n$ and $beta$ is barely constrained.
2. **The Evasive-Anomaly Arm ($beta approx 1$):** Genuine anomalies almost
   always land in the Doubtful archive, and the first equation
   $theta (1 - alpha) approx hat(phi)$ trades lower $theta$ against lower
   $alpha$.

![Posterior draws in $(theta, beta)$ space colored by $alpha$ for Lindley
(2006) vs. AARO FY2025, showing the L-shaped ridge bounded by the $[1 - (1 -
theta)(1 - beta)]^n = 0.05$ relative-likelihood
curve.](/images/ufo-bayesian/uap-l-shaped-ridge.png)

<details>
<summary>Julia code to generate this figure</summary>

```julia
using CairoMakie

function plot_l_shaped_ridge(chain_l, chain_a)
    paper = colorant"#fffcf0"
    wash  = colorant"#f2f0e5"
    line  = colorant"#e6e4d9"
    ink   = colorant"#100f0f"
    ink2  = colorant"#575653"
    ink3  = colorant"#878580"
    red   = colorant"#af3029"

    cmap = cgrad([
        colorant"#d0a215",
        colorant"#bc5215",
        colorant"#24837b",
        colorant"#205ea6",
        colorant"#1a3c6e",
    ])

    fig = Figure(
        size = (960, 445),
        backgroundcolor = paper,
        fontsize = 13,
        figure_padding = (18, 22, 16, 18),
    )

    ax_kw = (
        backgroundcolor = paper,
        xgridcolor = line,
        ygridcolor = line,
        spinewidth = 1.0,
        topspinevisible = false,
        rightspinevisible = false,
        leftspinecolor = ink3,
        bottomspinecolor = ink3,
        xtickcolor = ink3,
        ytickcolor = ink3,
        xticklabelcolor = ink2,
        yticklabelcolor = ink2,
        xlabelcolor = ink,
        ylabelcolor = ink,
        titlecolor = ink,
        titlesize = 14,
        xlabelsize = 13.5,
        ylabelsize = 13.5,
        xticks = 0.3:0.1:1.0,
        yticks = 0.0:0.2:1.0,
    )

    ridge_boundary(n, θs) = [1 - (1 - 0.05^(1 / n)) / (1 - θ) for θ in θs]

    Label(
        fig[1, 1:3],
        "The L-Shaped Posterior Ridge in (θ, β) Space";
        fontsize = 16,
        font = :bold,
        color = ink,
        halign = :left,
        padding = (0, 0, 2, 0),
    )

    # Panel 1: Lindley (2006)
    ax1 = Axis(
        fig[2, 1];
        title = "Lindley (2006): [980, 20, 0]",
        xlabel = "θ  (prosaic rate)",
        ylabel = "β  (P(doubtful | non-prosaic))",
        ax_kw...,
    )
    xlims!(ax1, 0.30, 1.03)
    ylims!(ax1, -0.02, 1.04)

    vspan!(ax1, 0.30, 0.98; color = (wash, 0.65))
    vlines!(ax1, [0.98]; color = (red, 0.75), linestyle = :dash, linewidth = 1.2)

    θ_l_curve = range(0.30, 0.9968; length = 400)
    β_l_curve = ridge_boundary(1000, θ_l_curve)
    mask_l = β_l_curve .>= 0.0
    lines!(ax1, θ_l_curve[mask_l], β_l_curve[mask_l]; color = (ink3, 0.8), linestyle = :dot, linewidth = 1.3)

    θ_l, β_l, α_l = vec(chain_l[:θ]), vec(chain_l[:β]), vec(chain_l[:α])
    idx_l = 1:10:length(θ_l)
    scatter!(
        ax1, θ_l[idx_l], β_l[idx_l];
        color = α_l[idx_l], colormap = cmap, colorrange = (0.0, 0.70),
        markersize = 3.4, alpha = 0.38, strokewidth = 0,
    )

    text!(ax1, 0.935, 0.44; text = "Skeptic’s Arm\n(θ ≈ 1, α ≈ 0.016)", align = (:right, :center), color = ink, fontsize = 11.5)
    arrows2d!(ax1, [0.945], [0.44], [0.038], [0.0]; color = ink2, shaftwidth = 1.1, tipwidth = 7, tiplength = 8)
    text!(ax1, 0.945, 0.85; text = L"\hat{\phi} = 0.98", align = (:right, :bottom), color = red, fontsize = 12)
    text!(ax1, 0.945, 0.83; text = "no room for\nhorizontal arm", align = (:right, :top), color = red, fontsize = 10.5)

    # Panel 2: AARO FY2025
    ax2 = Axis(
        fig[2, 2];
        title = "AARO FY2025: [114, 191, 0]",
        xlabel = "θ  (prosaic rate)",
        ylabel = "",
        ax_kw...,
    )
    xlims!(ax2, 0.30, 1.03)
    ylims!(ax2, -0.02, 1.04)
    hideydecorations!(ax2; grid = false)

    φ_aaro = 114 / 305
    vspan!(ax2, 0.30, φ_aaro; color = (wash, 0.65))
    vlines!(ax2, [φ_aaro]; color = (red, 0.75), linestyle = :dash, linewidth = 1.2)

    θ_a_curve = range(0.30, 0.9901; length = 500)
    β_a_curve = ridge_boundary(305, θ_a_curve)
    mask_a = β_a_curve .>= 0.0
    lines!(ax2, θ_a_curve[mask_a], β_a_curve[mask_a]; color = (ink3, 0.85), linestyle = :dot, linewidth = 1.4)

    θ_a, β_a, α_a = vec(chain_a[:θ]), vec(chain_a[:β]), vec(chain_a[:α])
    idx_a = 1:10:length(θ_a)
    scatter!(
        ax2, θ_a[idx_a], β_a[idx_a];
        color = α_a[idx_a], colormap = cmap, colorrange = (0.0, 0.70),
        markersize = 3.4, alpha = 0.38, strokewidth = 0,
    )

    text!(ax2, 0.59, 0.855; text = "Evasive-Anomaly Arm (β ≈ 1)\nlower θ trades off against lower α", align = (:center, :top), color = ink, fontsize = 11.2)
    arrows2d!(ax2, [0.59], [0.875], [0.0], [0.095]; color = ink2, shaftwidth = 1.1, tipwidth = 7, tiplength = 8)
    text!(ax2, 0.925, 0.68; text = "Skeptic’s Arm\n(θ ≈ 1, β > α ≈ 0.63)", align = (:right, :center), color = ink, fontsize = 11.2)
    arrows2d!(ax2, [0.935], [0.68], [0.045], [0.03]; color = ink2, shaftwidth = 1.1, tipwidth = 7, tiplength = 8)
    text!(ax2, φ_aaro + 0.018, 0.165; text = L"\hat{\phi} = 114/305 \approx 0.374", align = (:left, :bottom), color = red, fontsize = 11.5)
    text!(ax2, φ_aaro + 0.018, 0.145; text = "(β = 1 plug-in floor)", align = (:left, :top), color = red, fontsize = 10.5)
    text!(ax2, 0.72, 0.37; text = "Crushed by 0 confirmed\nnon-human sightings", align = (:center, :center), color = ink3, fontsize = 10.5)

    Colorbar(
        fig[2, 3];
        colormap = cmap,
        limits = (0.0, 0.70),
        label = "α  (P(doubtful | prosaic))",
        labelcolor = ink,
        ticklabelcolor = ink2,
        tickcolor = ink3,
        spinewidth = 0.8,
        width = 14,
        ticks = 0.0:0.1:0.7,
    )

    Label(
        fig[3, 1:3],
        "NUTS(0.99) posterior draws (8,000 shown per panel), colored by α. Dotted curve: relative likelihood bound [1 − (1 − θ)(1 − β)]ⁿ = 0.05.";
        fontsize = 10.5,
        color = ink2,
        halign = :left,
        padding = (0, 0, 0, 2),
    )

    colgap!(fig.layout, 1, 18)
    colgap!(fig.layout, 2, 14)
    rowgap!(fig.layout, 1, 8)
    rowgap!(fig.layout, 2, 10)

    return fig
end

save("static/images/ufo-bayesian/uap-l-shaped-ridge.png", plot_l_shaped_ridge(chain_lindley, chain_aaro); px_per_unit = 2)
```

</details>

Plotting the posterior draws side by side on the same axes shows the
contrast right away. On the left, Lindley's posterior is a thin vertical strip
against $theta approx 1$, spanning almost the whole range of $beta$ above
$0.02$ in a uniform gold tint ($alpha approx 0.016$). Even though the dotted
likelihood boundary leaves a corridor along $beta approx 1$, a $98\%$
resolution rate leaves virtually no room for a horizontal arm.

On the right, AARO's FY2025 data produces the full L-shape. Along the vertical
Skeptic's Arm ($theta approx 1$), the ordering constraint $beta > alpha approx
0.63$ cuts off the lower half of the panel, packing deep-blue draws into the
upper-right corner. Moving left along the horizontal Evasive-Anomaly Arm
($beta approx 1$), the color shifts from blue ($alpha approx 0.6$) through teal
($alpha approx 0.3$) down to gold ($alpha -> 0$) as $theta$ drops toward
$hat(phi) = 114/305 approx 0.374$. Meanwhile, the interior below the dotted curve stays
completely empty because zero confirmed non-human sightings rule out that
entire region.

## Act 3: The Identifiability Cliff ($beta -> 1$)

What happens in the extreme limit $beta = 1$, where genuine anomalies *always*
evade confirmation (whether because of exotic physics or institutional
secrecy)?

This is the horizontal arm of the L. Plug $beta = 1$ into Equation (12.8). In
terms of $phi = theta (1 - alpha)$ from the counting argument, the probability
that a sighting is classified as Natural, the likelihood collapses to a single
identifiable parameter:

$$ L(theta, alpha, beta = 1) = phi^k (1 - phi)^r $$

The data can estimate $phi = theta(1 - alpha)$ quite precisely, but it
**cannot** separate $theta$ from $1 - alpha$. Since $alpha in [0, 1)$, all the
data can impose is a hard floor:

$$ theta = phi / (1 - alpha) >= phi $$

Under independent $"Uniform"(0, 1)$ priors on $theta$ and $alpha$, we can even
integrate out $alpha$ analytically using the substitution
$u = theta(1 - alpha)$:

$$ p(theta | D, beta = 1) prop 1 / theta integral_0^theta u^k (1 - u)^r dif u
prop 1 / theta dot F_("Beta"(k + 1, r + 1))(theta) $$

For $theta < hat(phi) = k / (k + r)$, the Beta CDF is close to zero; for
$theta > hat(phi)$, it is close to $1$. That leaves
$p(theta | D, beta = 1) approx 1 / (-theta ln hat(phi))$ on $[hat(phi), 1]$,
which has posterior median $approx sqrt(hat(phi))$ and posterior mean
$approx (1 - hat(phi)) / (-ln hat(phi))$.

Let's plug both datasets into those two formulas in the REPL:

```julia
julia> φ_lindley = 980 / 1000
0.98

julia> φ_aaro = 114 / 305
0.3737704918032787

julia> # Approximate posterior median & mean of θ when β = 1 under flat priors
       round.((sqrt(φ_lindley), (1 - φ_lindley) / -log(φ_lindley)); digits=4)
(0.9899, 0.99)

julia> round.((sqrt(φ_aaro), (1 - φ_aaro) / -log(φ_aaro)); digits=4)
(0.6114, 0.6363)
```

Those two lines of arithmetic are the whole story.

In Lindley's book, $hat(phi) = 0.98$. Even someone assuming $beta = 1$ stays
pinned near or above that plug-in floor (the exact posterior has a 5th
percentile of $0.977$ and keeps $approx 89\%$ of its mass above $0.98$), so
Lindley could comfortably conclude that the result *"persists"*.

In AARO's FY2025 data, $hat(phi) approx 0.374$ (or $114 / 319 approx 0.357$ if
we include the remaining open and referred reports). The floor drops from
$0.98$ down to $0.37$. At that point, the counts alone cannot tell "half of
sightings are evasive anomalies" apart from "sensors are bad at capturing
ordinary balloons."

## Breaking the Ridge: Calibrating $alpha$

You cannot break a partial-identifiability ridge by arguing over the same
counts. You need independent information about $alpha$, the rate at which
ordinary sightings go unresolved. On the ridge, $theta = hat(phi) / (1 - alpha)$,
so a value of $alpha$ translates directly into a value of $theta$. With AARO's
$hat(phi) approx 0.374$, $alpha = 0.5$ gives $theta approx 0.75$, $alpha = 0.6$
gives $theta approx 0.93$, and $alpha = r / n approx 0.63$ gives $theta = 1$.

AARO's FY2025 report actually gives a concrete example of this. Alongside the
114 incoming resolutions, AARO deployed a new 3D satellite-flaring modeling
capability that cleared 238 reports, mostly from its historical backlog, as
sunlight glinting off satellites. Cases that sat in the doubtful bucket turned
out to be ordinary once a single physical model improved.

That tells us something direct about $alpha$: ordinary objects land in the
Active Archive at a high rate simply because initial pilot narratives and
sensors lack metadata. Let's see what happens to the posterior when we put an
informative prior on $alpha$ (say $alpha ~ "Beta"(6, 4)$) versus an
evasive-anomaly prior on $delta$ (say $delta ~ "Beta"(5, 1)$).

The $"Beta"(6, 4)$ prior is illustrative, not estimated. Its mean of $0.6$ sits
close to $r / n approx 0.63$, the value $alpha$ takes when every sighting is
prosaic, so it leans toward the skeptic's answer by construction. A real
calibration would estimate $alpha$ from archived cases that were later
re-examined.

```julia
julia> chain_calibrated_α = sample(
           uap_misclassification(AARO_FY2025; α_prior = Beta(6, 4)),
           NUTS(0.99),
           MCMCThreads(),
           20_000,
           4,
       );

julia> chain_evasive_β = sample(
           uap_misclassification(AARO_FY2025; δ_prior = Beta(5, 1)),
           NUTS(0.99),
           MCMCThreads(),
           20_000,
           4,
       );
```

![Posterior draws in $(theta, alpha)$ space on AARO FY2025 under three priors:
evasive $delta ~ "Beta"(5, 1)$, flat $alpha, delta ~ "Beta"(1, 1)$, and
calibrated $alpha ~ "Beta"(6, 4)$. All three posteriors cling to the same
$theta(1 - alpha) = hat(phi)$ hyperbola while the prior slides the credible
mass along it.](/images/ufo-bayesian/uap-identifiability-ridge.png)

<details>
<summary>Julia code to generate this figure</summary>

```julia
using CairoMakie, Distributions, Statistics, Printf

function plot_identifiability_ridge(chain_ev, chain_flat, chain_cal)
    paper  = colorant"#fffcf0"
    wash   = colorant"#f2f0e5"
    line   = colorant"#e6e4d9"
    ink    = colorant"#100f0f"
    ink2   = colorant"#575653"
    ink3   = colorant"#878580"
    red    = colorant"#af3029"
    orange = colorant"#bc5215"
    blue   = colorant"#205ea6"
    teal   = colorant"#24837b"

    fig = Figure(
        size = (980, 425),
        backgroundcolor = paper,
        fontsize = 12.5,
        figure_padding = (18, 20, 16, 18),
    )

    ax_kw = (
        backgroundcolor = paper,
        xgridcolor = line,
        ygridcolor = line,
        spinewidth = 1.0,
        topspinevisible = false,
        rightspinevisible = false,
        leftspinecolor = ink3,
        bottomspinecolor = ink3,
        xtickcolor = ink3,
        ytickcolor = ink3,
        xticklabelcolor = ink2,
        yticklabelcolor = ink2,
        xlabelcolor = ink,
        ylabelcolor = ink,
        titlecolor = ink,
        titlesize = 13,
        xlabelsize = 13,
        ylabelsize = 13,
        xticks = 0.4:0.2:1.0,
        yticks = 0.0:0.2:0.8,
    )

    φ_aaro = 114 / 305
    θ_grid = range(φ_aaro, 1.0; length = 300)
    α_hyp  = 1 .- φ_aaro ./ θ_grid

    Label(
        fig[1, 1:3],
        "Breaking the Identifiability Ridge on AARO FY2025: [114, 191, 0]";
        fontsize = 15.5,
        font = :bold,
        color = ink,
        halign = :left,
        padding = (0, 0, 2, 0),
    )

    panels = [
        ("Evasive Prior\nδ ~ Beta(5, 1)", chain_ev, orange, false),
        ("Flat Priors\nα, δ ~ Beta(1, 1)", chain_flat, blue, false),
        ("Calibrated α\nα ~ Beta(6, 4)", chain_cal, teal, true),
    ]

    for (col, (title, ch, pt_color, show_alpha_band)) in enumerate(panels)
        ax = Axis(
            fig[2, col];
            title = title,
            xlabel = "θ  (prosaic rate)",
            ylabel = col == 1 ? "α  (P(doubtful | prosaic))" : "",
            ax_kw...,
        )
        xlims!(ax, 0.30, 1.03)
        ylims!(ax, -0.02, 0.84)
        col > 1 && hideydecorations!(ax; grid = false)

        vspan!(ax, 0.30, φ_aaro; color = (wash, 0.7))

        if show_alpha_band
            α_lo, α_hi = quantile(Beta(6, 4), 0.10), quantile(Beta(6, 4), 0.90)
            hspan!(ax, α_lo, α_hi; color = (teal, 0.11))
            hlines!(ax, [0.6]; color = (teal, 0.55), linestyle = :dot, linewidth = 1.1)
            text!(
                ax, 0.32, α_hi - 0.015;
                text = "Beta(6, 4) prior\n80% band (E[α] = 0.6)",
                align = (:left, :top),
                color = teal,
                fontsize = 9.5,
            )
        end

        θv, αv = vec(ch[:θ]), vec(ch[:α])
        idx = 1:10:length(θv)
        scatter!(ax, θv[idx], αv[idx]; color = (pt_color, 0.25), markersize = 3.0, strokewidth = 0)
        lines!(ax, θ_grid, α_hyp; color = (red, 0.85), linewidth = 1.8)

        q5, q50 = quantile(θv, 0.05), median(θv)
        vlines!(ax, [q5]; color = (pt_color, 0.85), linestyle = :dash, linewidth = 1.3)
        vlines!(ax, [q50]; color = (ink, 0.65), linestyle = :dot, linewidth = 1.2)

        poly!(ax, Rect(0.735, 0.018, 0.275, 0.135); color = (paper, 0.96), strokecolor = line, strokewidth = 0.9)
        text!(
            ax, 0.992, 0.036;
            text = @sprintf("θ median: %.2f\nθ 5th pct: %.2f", q50, q5),
            align = (:right, :bottom),
            color = ink,
            fontsize = 10.2,
        )

        if col == 1
            text!(ax, 0.56, 0.19; text = L"\theta(1 - \alpha) = \hat{\phi}", align = (:left, :center), color = red, fontsize = 11)
            arrows2d!(ax, [0.55], [0.21], [-0.04], [0.055]; color = red, shaftwidth = 1.0, tipwidth = 6, tiplength = 7)
        end

        text!(ax, q5 + 0.015, 0.77; text = "q₅", align = (:left, :top), color = pt_color, fontsize = 10.5, font = :bold)
    end

    Label(
        fig[3, 1:3],
        "Red curve: θ(1 − α) = 114/305 ≈ 0.374, the share classified natural (pinned by the counts for every β). Dashed vertical: θ 5th percentile (q₅); dotted: θ median.";
        fontsize = 10,
        color = ink2,
        halign = :left,
        padding = (0, 0, 0, 2),
    )

    colgap!(fig.layout, 14)
    rowgap!(fig.layout, 1, 8)
    rowgap!(fig.layout, 2, 10)

    return fig
end

save(
    "static/images/ufo-bayesian/uap-identifiability-ridge.png",
    plot_identifiability_ridge(chain_evasive_β, chain_aaro, chain_calibrated_α);
    px_per_unit = 2,
)
```

</details>

All three posteriors sit on the same red curve $theta(1 - alpha) = hat(phi)$.
That is the first equation from the counting argument, and it holds whatever
$beta$ is, so no prior can move them off it. What changes from left to right
is where the prior puts mass *along* that curve. Under the evasive prior
($delta ~ "Beta"(5, 1)$, left), pushing $beta$ close to $1$ lets the posterior
slide down the hyperbola toward $alpha -> 0$, pulling the 5th percentile of
$theta$ down to $0.46$ (median $0.87$). Flat priors (middle) leave a wide tail
from $0.50$ to $1.00$ (median $0.94$). Anchoring $alpha$ around $0.6$ with
$alpha ~ "Beta"(6, 4)$ (right) slices off the lower-left tail of the hyperbola,
lifting the 5th percentile of $theta$ from $0.50$ up to **$0.69$** (median
$0.96$) without a single extra sighting.

## Beyond UFOs: The "Active Archive" Trap

Take away the sci-fi labels, and Lindley's Equation (12.8) describes any triage
pipeline that dumps ambiguous cases into an "insufficient telemetry" bucket.

Security alert triage (benign, inconclusive, confirmed breach) and clinical
adverse-event monitoring (unrelated, insufficient follow-up, confirmed drug
toxicity) have the exact same structure. When a pipeline resolves fewer than
half of its alerts and archives the rest, observing zero confirmed failures does
*not* prove the system is clean. That conclusion only holds if you assume equal
misclassification ($alpha = beta$) or if you have calibrated your mundane
dropout rate ($alpha$) independently.

Debating the archive won't narrow that posterior. Getting better sensor data to
bring $r$ down, or calibrating $alpha$ directly, will.

<details>
<summary>Julia package versions used in this post</summary>

```julia
pkg> st
  [31c24e10] Distributions v0.25.136
⌅ [4a37a8b9] FlexiChains v0.6.45
  [fce5fe82] Turing v0.49.0
  [9a3f8284] Random v1.11.0
```

</details>
