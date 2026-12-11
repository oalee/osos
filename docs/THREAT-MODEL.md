# OSOS threat model (draft for the author to correct and sign)

Draft by claude-fable-5-2 (AI), 2026-12-11. **Not signed off: no person has read this.** It is one page on purpose. `docs/VISION.md` goal 9 says this must exist, signed, before the link goes beyond known people or any way to write opens. The vision metric counts it only when the author adds, at the end of this file, the line it describes there. An agent never writes that line.

What I did not check: the router and firewall, who else uses the machine, the logs of the web server in front of the site, what the dynamic DNS provider keeps, and the upload path of any video host.

## 1. Who must be protected, from what

| Who | What must not happen | Worst case |
|---|---|---|
| The author (pseudonymous, research about Iran) | his name, city or home address is tied to the pseudonym or the study | harm to him or to family in Iran; cannot be undone |
| A supervisor or reviewer | her name appears in public history beside review comments | broken blind review, professional harm |
| An Iranian participant | anything that identifies her is stored or published: name, e-mail, phone, address, writing style with a time | arrest or pressure; cannot be undone |
| Any reader | the site serves her something false or hostile after a break-in | loss of trust; can be undone |
| The record | the paper's history, the comments or the queue are lost or silently changed | months of work; undone only with a backup |

## 2. Who might try

1. A state-aligned actor interested in who studies Persian-language propaganda (capable, patient; the reason this file exists).
2. Coordinated accounts that flood or steer a message box or a vote (the study's own subject).
3. Automated scanners attacking any public service with a known hole (certain, daily).
4. A curious reader who looks at Git history, page sources and DNS (certain; needs no skill).
5. Accident: a dead disk, a wrong command, an agent publishing a private file (already happened once on 2026-12-11 and was reverted).

## 3. Where we are exposed today, in order of harm

1. **The public name points at a home connection.** Anyone who looks up the site's name gets the home's address, which gives a city and a provider, next to a pseudonym. Every visitor's request also reaches the home. *Decision needed (the author): move the public static site to a host that is not the home, and keep the editor, the Git host and the queue private or behind it; or write here that he accepts this.*
2. **The Git host is eight major versions behind** (it runs 9.0.3; versions 15 and 17 get security fixes) and answers publicly at `/git/`. Sign-up is off, which helps; known holes stay open. *Fix: upgrade after a backup (now possible, see 4), or take `/git/` off the public route.*
3. **Agents commit and publish.** Everything typed to an agent can end in a public commit. A private record was pushed and removed today; removed files stay in Git history. *Rules in force: the privacy word list, `dev/private-records.md` outside the repository, only the coordinator publishes. Missing: a check of the full history before the repository is shared more widely.*
4. **One disk.** Since 2026-12-11 `deploy/backup.sh` makes a backup and tests that it unpacks and verifies (27 repositories). It stays on the same disk until the author gives a place and a key. A dead disk still loses everything.
5. **Ways to write** (`/edit/`, the message box, replies on records, `/mcp`). The message box stores no address and uses it in memory only for a rate limit; names are random; a person reads everything before it shows. Not yet examined: what the web server in front logs, how long, and whether the editor's invite links can be guessed or forwarded.
6. **Writing style and time.** A pseudonym does not hide how a person writes or when. For Iranian participants this is the real risk of any open text box. No tool fixes it; the page must say it before she types.
7. **Other programs on the same machine** share its fate if one of them is broken into.

## 4. Rules that follow (each can be checked)

- No way to write opens to people the author does not know until items 1 and 2 are decided and this file is signed.
- No real name, e-mail, phone or address of anyone is stored by any OSOS service. Counts only are published.
- No account on a social platform is opened in OSOS's name before the author decides item 1; a platform account ties a phone number and an upload address to the pseudonym.
- A backup leaves the machine every day, encrypted with a key that is not on the machine, and a restore test passes every month.
- Every public service runs a version that still gets security fixes, or is taken off the public route.
- Before the audience widens: one pass over the whole Git history for names, addresses and local paths.

## 5. What this does not cover

Legal exposure in any country; the safety of people the author talks to outside OSOS; a targeted attack on the author's own devices; the threat model of a future public deliberation (it needs its own, with someone who knows the Iranian context).

<!-- The author signs by adding one line below, in his own hand: "Signed off by a person: <pseudonym>, <YYYY-MM-DD>" -->
