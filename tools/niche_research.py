"""
Newsletter niche research tool.
Usage: python tools/niche_research.py "AI tools for real estate agents"
"""

import argparse
import sys
import re
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime

import httpx
from bs4 import BeautifulSoup


# ─── Data model ───────────────────────────────────────────────────────────────

@dataclass
class Newsletter:
    name: str
    platform: str  # "beehiiv" | "substack" | "mock"
    url: str
    description: str
    subscriber_estimate: Optional[int]
    post_frequency: Optional[str]
    engagement_signal: str
    score: int = 0


# ─── Mock fallback data ───────────────────────────────────────────────────────

MOCK_NEWSLETTERS: list[Newsletter] = [
    Newsletter("The Hustle", "mock", "https://thehustle.co", "Business and tech news for entrepreneurs", 2_000_000, "daily", "Featured, high engagement", 0),
    Newsletter("Morning Brew", "mock", "https://morningbrew.com", "Daily business news", 4_000_000, "daily", "Featured, very high engagement", 0),
    Newsletter("TLDR", "mock", "https://tldr.tech", "Tech news in 5 minutes", 1_200_000, "daily", "Featured, high engagement", 0),
    Newsletter("Not Boring", "mock", "https://notboring.co", "Business strategy deep dives", 180_000, "weekly", "High engagement, long-form", 0),
    Newsletter("Lenny's Newsletter", "mock", "https://lennysnewsletter.com", "Product management insights", 500_000, "weekly", "Featured, premium subscribers", 0),
    Newsletter("The Profile", "mock", "https://theprofile.co", "Deep dives on successful people", 200_000, "weekly", "Curated, loyal audience", 0),
    Newsletter("Stratechery", "mock", "https://stratechery.com", "Tech strategy analysis", 150_000, "3x/week", "High engagement, paid tier", 0),
    Newsletter("CB Insights Newsletter", "mock", "https://cbinsights.com", "Market intelligence and trends", 900_000, "weekly", "B2B focused, high open rates", 0),
    Newsletter("Product Hunt Daily", "mock", "https://producthunt.com", "Latest product launches", 500_000, "daily", "Tech community focused", 0),
    Newsletter("Indie Hackers", "mock", "https://indiehackers.com", "Bootstrapped founder stories", 60_000, "weekly", "Community driven", 0),
    Newsletter("Superhuman", "mock", "https://superhuman.com", "Productivity and tools for professionals", 400_000, "weekly", "High engagement, niche focus", 0),
    Newsletter("The Browser", "mock", "https://thebrowser.com", "Curated reading for curious minds", 75_000, "daily", "Premium subscribers, intellectual", 0),
    Newsletter("The Information", "mock", "https://theinformation.com", "Exclusive tech journalism", 35_000, "daily", "High-value paid subscribers", 0),
    Newsletter("Axios Pro Rata", "mock", "https://axios.com", "Venture capital and private equity", 300_000, "daily", "Finance professional audience", 0),
    Newsletter("The Diff", "mock", "https://thediff.co", "Finance and technology intersections", 50_000, "weekly", "Analytical, niche professional audience", 0),
    Newsletter("Dense Discovery", "mock", "https://densediscovery.com", "Design, tech, and society", 30_000, "weekly", "Design professional community", 0),
    Newsletter("Milk Road", "mock", "https://milkroad.com", "Crypto made simple", 250_000, "daily", "Crypto community, rapid growth", 0),
    Newsletter("NextDraft", "mock", "https://nextdraft.com", "Daily news curation", 120_000, "daily", "Long-running loyal audience", 0),
    Newsletter("The Generalist", "mock", "https://thegeneralist.substack.com", "Technology and business deep dives", 90_000, "weekly", "High-quality long-form", 0),
    Newsletter("Finimize", "mock", "https://finimize.com", "Finance news simplified", 1_000_000, "daily", "Global finance audience", 0),
]


# ─── Scraping layer ───────────────────────────────────────────────────────────

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def fetch_page(url: str, timeout: int = 15) -> Optional[str]:
    try:
        response = httpx.get(url, headers=HEADERS, timeout=timeout, follow_redirects=True)
        response.raise_for_status()
        return response.text
    except (httpx.RequestError, httpx.HTTPStatusError):
        return None


def parse_subscriber_count(text: str) -> Optional[int]:
    text = text.lower().replace(",", "")
    m = re.search(r"([\d.]+)\s*([km]?)\s*(?:subscribers?|readers?|subscribers)", text)
    if not m:
        m = re.search(r"([\d.]+)\s*([km])\b", text)
    if not m:
        return None
    num = float(m.group(1))
    suffix = m.group(2)
    if suffix == "k":
        num *= 1_000
    elif suffix == "m":
        num *= 1_000_000
    return int(num)


def parse_frequency(text: str) -> Optional[str]:
    text = text.lower()
    if "daily" in text or "every day" in text:
        return "daily"
    if "3x" in text or "three times" in text:
        return "3x/week"
    if "2x" in text or "twice" in text:
        return "2x/week"
    if "weekly" in text or "every week" in text or "once a week" in text:
        return "weekly"
    if "biweekly" in text or "bi-weekly" in text or "every two weeks" in text:
        return "biweekly"
    if "monthly" in text:
        return "monthly"
    return None


def scrape_beehiiv_discover(topic: str) -> list[Newsletter]:
    encoded = topic.replace(" ", "+")
    html = fetch_page(f"https://www.beehiiv.com/discover?q={encoded}")
    if not html:
        return []
    soup = BeautifulSoup(html, "lxml")
    results = []
    selectors = [
        ".discover-card",
        "[data-testid='newsletter-card']",
        ".newsletter-card",
        "article",
        "[class*='newsletter']",
    ]
    cards = []
    for sel in selectors:
        cards = soup.select(sel)
        if cards:
            break
    for card in cards[:15]:
        name_el = card.select_one("h2, h3, [class*='name'], [class*='title']")
        desc_el = card.select_one("p, [class*='description'], [class*='desc']")
        link_el = card.select_one("a[href]")
        if not name_el:
            continue
        name = name_el.get_text(strip=True)
        desc = desc_el.get_text(strip=True) if desc_el else ""
        url = link_el["href"] if link_el else "https://beehiiv.com"
        if not url.startswith("http"):
            url = f"https://beehiiv.com{url}"
        full_text = card.get_text(" ", strip=True)
        subs = parse_subscriber_count(full_text)
        freq = parse_frequency(full_text)
        results.append(Newsletter(
            name=name,
            platform="beehiiv",
            url=url,
            description=desc,
            subscriber_estimate=subs,
            post_frequency=freq,
            engagement_signal="Beehiiv Discover listing",
        ))
    return results


def scrape_substack_leaderboard(topic: str) -> list[Newsletter]:
    encoded = topic.replace(" ", "%20")
    html = fetch_page(f"https://substack.com/search?q={encoded}&type=publication")
    if not html:
        return []
    soup = BeautifulSoup(html, "lxml")
    results = []
    selectors = [
        ".pub-preview",
        "[class*='publication']",
        "[class*='pub-']",
        ".search-result",
        "article",
    ]
    cards = []
    for sel in selectors:
        cards = soup.select(sel)
        if len(cards) >= 3:
            break
    for card in cards[:10]:
        name_el = card.select_one("h2, h3, [class*='name'], [class*='title'], strong")
        desc_el = card.select_one("p, [class*='description'], [class*='desc']")
        link_el = card.select_one("a[href]")
        if not name_el:
            continue
        name = name_el.get_text(strip=True)
        desc = desc_el.get_text(strip=True) if desc_el else ""
        url = link_el["href"] if link_el else "https://substack.com"
        if not url.startswith("http"):
            url = f"https://substack.com{url}"
        full_text = card.get_text(" ", strip=True)
        subs = parse_subscriber_count(full_text)
        freq = parse_frequency(full_text)
        results.append(Newsletter(
            name=name,
            platform="substack",
            url=url,
            description=desc,
            subscriber_estimate=subs,
            post_frequency=freq,
            engagement_signal="Substack search result",
        ))
    return results


# ─── Scoring ──────────────────────────────────────────────────────────────────

SUBSCRIBER_TIERS = [
    (500_000, 40), (100_000, 35), (50_000, 28),
    (10_000, 20), (5_000, 12), (1_000, 6), (0, 2),
]

FREQUENCY_SCORES = {
    "daily": 30, "5x/week": 28, "3x/week": 25,
    "2x/week": 22, "weekly": 18, "biweekly": 12,
    "monthly": 6,
}


def score_newsletter(nl: Newsletter) -> Newsletter:
    sub_score = next(
        (pts for threshold, pts in SUBSCRIBER_TIERS
         if (nl.subscriber_estimate or 0) >= threshold), 2
    )
    freq_key = (nl.post_frequency or "").lower().replace(" ", "").replace("/", "/")
    freq_score = FREQUENCY_SCORES.get(freq_key, 5)
    eng_score = 20 if "featured" in nl.engagement_signal.lower() else 10
    nl.score = min(sub_score + freq_score + eng_score, 100)
    return nl


def score_all(newsletters: list[Newsletter]) -> list[Newsletter]:
    return sorted(
        [score_newsletter(nl) for nl in newsletters],
        key=lambda n: n.score,
        reverse=True,
    )


# ─── Gap analysis ─────────────────────────────────────────────────────────────

def identify_positioning_gaps(newsletters: list[Newsletter]) -> list[str]:
    gaps = []
    frequencies = [nl.post_frequency for nl in newsletters if nl.post_frequency]
    freq_counts: dict[str, int] = {}
    for f in frequencies:
        freq_counts[f] = freq_counts.get(f, 0) + 1

    if freq_counts.get("weekly", 0) > freq_counts.get("daily", 0) * 2:
        gaps.append("Most competitors post weekly — a 2x/week cadence could stand out with more consistent touchpoints.")
    if freq_counts.get("daily", 0) > 5:
        gaps.append("High daily-send competition signals reader fatigue — a curated weekly deep-dive format may be underserved.")

    sub_counts = [nl.subscriber_estimate for nl in newsletters if nl.subscriber_estimate]
    if sub_counts:
        avg_subs = sum(sub_counts) / len(sub_counts)
        if avg_subs > 100_000:
            gaps.append("Most established players are large-audience generalists — a tightly focused sub-niche could own a smaller but more loyal audience.")
        else:
            gaps.append("The niche has mostly smaller newsletters, suggesting room for a well-resourced entrant to move fast and become the authority.")

    platforms = [nl.platform for nl in newsletters]
    beehiiv_count = platforms.count("beehiiv")
    substack_count = platforms.count("substack")
    if substack_count > beehiiv_count * 2:
        gaps.append("Substack dominates this niche — launching on Beehiiv could differentiate on platform alone and access a different discovery audience.")
    elif beehiiv_count > substack_count * 2:
        gaps.append("Beehiiv dominates this niche — Substack's larger mindshare may offer better organic discovery for a new entrant.")

    gaps.append("Contrarian angle opportunity: if most newsletters celebrate wins and tools, a critical/skeptical voice that calls out hype could fill an underserved position.")
    gaps.append("Format gap check: if competitors use text-heavy essays, a structured weekly roundup with scoring/ratings could differentiate on scannability.")

    return gaps[:5]


# ─── Report writer ────────────────────────────────────────────────────────────

def write_niche_report(
    topic: str,
    newsletters: list[Newsletter],
    gaps: list[str],
    output_path: Path,
    used_mock: bool,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        f"# Niche Research Report: {topic}",
        f"*Generated: {now}*",
        "",
    ]
    if used_mock:
        lines += [
            "> **WARNING**: Live scraping failed or returned insufficient data.",
            "> This report uses mock/fallback data as a structural template.",
            "> Verify all data independently before making decisions based on this report.",
            "",
        ]
    lines += [
        "## Top Newsletters in Adjacent Space",
        "",
        "| Rank | Name | Platform | Est. Subscribers | Frequency | Score |",
        "|------|------|----------|-----------------|-----------|-------|",
    ]
    for i, nl in enumerate(newsletters[:20], 1):
        sub_str = f"{nl.subscriber_estimate:,}" if nl.subscriber_estimate else "Unknown"
        freq_str = nl.post_frequency or "Unknown"
        lines.append(
            f"| {i} | [{nl.name}]({nl.url}) | {nl.platform.title()} | "
            f"{sub_str} | {freq_str} | {nl.score}/100 |"
        )
    lines += [
        "",
        "## Newsletter Descriptions",
        "",
    ]
    for nl in newsletters[:10]:
        if nl.description:
            lines.append(f"**{nl.name}** ({nl.platform.title()}): {nl.description}")
            lines.append("")
    lines += [
        "## Positioning Gap Analysis",
        "",
    ]
    for gap in gaps:
        lines.append(f"- {gap}")
    lines += [
        "",
        "---",
        "",
        "## ⛔ STOP — Human Review Required",
        "",
        "This report must be reviewed by the founder **before Stage 2 begins**.",
        "",
        "Questions to answer before approving:",
        "- Is this niche worth pursuing given the competition?",
        "- Which positioning gap(s) align with the founder's authentic expertise?",
        "- Are there 3–5 newsletters here you'd want to be compared to?",
        "- Is the market large enough to build to 10,000 subscribers in 12 months?",
        "",
        "**Do not proceed without explicit written approval.**",
        "This is the cheapest place to kill a bad idea.",
    ]
    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nReport written to: {output_path}")


# ─── Entry point ──────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Newsletter niche research tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='Example: python tools/niche_research.py "AI tools for real estate agents"',
    )
    parser.add_argument("topic", help="Niche/topic to research")
    parser.add_argument("--output", default=".tmp/niche_report.md", help="Output path")
    args = parser.parse_args()

    print(f"Researching niche: {args.topic}")
    print("Scraping Beehiiv Discover...")
    beehiiv_results = scrape_beehiiv_discover(args.topic)
    print(f"  Found {len(beehiiv_results)} results from Beehiiv")

    print("Scraping Substack leaderboard...")
    substack_results = scrape_substack_leaderboard(args.topic)
    print(f"  Found {len(substack_results)} results from Substack")

    all_results = beehiiv_results + substack_results
    used_mock = False

    if len(all_results) < 5:
        print("\nWARNING: Insufficient live data. Using mock/fallback dataset.")
        all_results = MOCK_NEWSLETTERS.copy()
        used_mock = True

    scored = score_all(all_results)[:20]
    gaps = identify_positioning_gaps(scored)
    write_niche_report(
        topic=args.topic,
        newsletters=scored,
        gaps=gaps,
        output_path=Path(args.output),
        used_mock=used_mock,
    )


if __name__ == "__main__":
    main()
