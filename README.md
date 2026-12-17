# Splitmas

Split group expenses in one line, inside ASI:One or on the web.

**Try the agent:** search `splitmas` on [ASI:One](https://asi1.ai) or open its
[Agentverse profile](https://agentverse.ai/agents/details/agent1qvxwjyeea9yeq9dja8ce8x7r9w5qxschvdx54q3u7vdqe29udexkgvx0v7u/profile).

Send one line naming who paid what:

```
Ana paid 300k IDR, Budi paid 150k IDR, Citra paid 0 IDR
```

Splitmas replies with the total, the equal share, a per-expense breakdown
(each payment converted into the settlement currency, with the FX rate used),
and the fewest repayments to settle up, plus a copyable summary for your
group chat. Mixed currencies work too; live exchange rates come from
frankfurter.app.

Also understood, in English or Indonesian:

```
Ana bayar Rp300.000, Budi bayar Rp150.000, Citra tidak bayar
Ana paid 300k IDR, Budi paid 0 IDR, tip 10%
split 450k IDR among Ana, Budi, Citra
Ana paid 20 USD, Budi paid 300k IDR, Citra paid 0, settle in USD
Ana (2 shares) paid 300k IDR, Budi paid 0 IDR, Citra paid 0 IDR
```

Mark someone `(2 shares)` for a double share (couples, bigger rooms). Add `settle in <currency>` to choose the settlement currency; the copyable
WhatsApp summary includes the per-expense breakdown. The same person can pay
in several currencies — every payment counts, and tip/tax appears as its
own breakdown line so the lines add up to the total.

Built for Merry Shipmas 2026, Fetch.ai lane. The web version is `index.html`
(GitHub Pages); the ASI:One agent lives in `agent/`.
