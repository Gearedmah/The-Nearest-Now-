# All the pieces together: predictions, written before the scored run (29 Dec 2026)

Sean: "Definitely try and fix it however you can think of to fix it." The aim: one
model that lasts, keeps three as three, totals to 0, and still makes something new.
About the model only.

## The model

WAS, IS and WILL BE share one center, a store. Everything that leaves a corner goes to
the store, and everything a corner gets comes out of it:

    get   = (store / total) · hump(what the last corner held, T ago) · gate(what I hold)
    lose  = own drain · what I hold,  all of it into the store
    hump(x) = x / (1 + x^n)      too much means less
    gate(x) = 1 / (1 + (x/w)^m)  open when nearly empty, shut when full

- **From the swap:** what one loses goes to the others (through the store). The two
  bits trading places is **not** in here; only passing the loss on is.
- **From the bridge:** the shared center, energy crossing at once, and the gate.
- **From the triangle:** the late news of the last corner, and the hump.

## Practice first, and what it showed

I tried designs on 100 practice settings (seed 1, a shorter run), and chose this one
and its ranges by what worked there: about a third never repeated, corners stayed far
apart, and without the hump or the passing on, none did. **The gate did not help in
practice.** So this is a check that the result holds on settings it has not seen, not
a blind guess. The marks are set below what practice showed.

## The scored run

300 fresh settings (seed 2912), two starts, read from time 500 to 2500. T 0.5 to 30,
n and m 2 to 10, each corner its own drain 0.05 to 0.5, total 5 to 40 (even on a log
scale), w 2 to 4.

1. **Totals to 0** to one part in a billion, and nothing goes below zero.
2. **Lasts:** at least 150 still move at the end, from each start.
3. **New:** at least 60 never repeat, from each start.
4. **Three stay three:** in at least 90% of those, the corners stay over 10% apart.
5. **Every piece earns its place:** taking out each one costs at least 15 that never
   repeat (first start): (a) passing the loss on, (b) the hump, (c) the late news,
   (d) the gate.

I expect 1 to 4 and 5a, 5b, 5c to hold, and 5d to fail. Also run, not scored: half the
step size. No setting, range or mark changed after seeing results.
