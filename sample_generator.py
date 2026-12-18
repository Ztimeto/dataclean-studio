"""Generate a realistic messy customer CSV for trying the app."""

import csv
from pathlib import Path

HEADERS = [
    " Customer ID ",
    "Full Name",
    "Email  Address",
    "Join Date",
    "City",
    "Annual Spend",
    "Status",
    "",
]

ROWS = [
    ["CUST-001", "  Amelia Hart ", "AMELIA.HART@Example.COM", "2024-01-05", " Austin ", "12400", "active", ""],
    ["CUST-002", "Marcus Webb", "marcus.webb@example.com", "05/02/2024", "Denver", "8300", "active", ""],
    ["CUST-003", "Priya Nair", "PRIYA.NAIR@EXAMPLE.COM", "Jan 12, 2024", "Seattle", "", "active", ""],
    ["CUST-004", "  Tom Okafor", "tom.okafor@example.com", "2024-02-01", "Chicago", "15250", "active", ""],
    ["CUST-005", "Lena Fischer", "lena.fischer@example.com", "18/02/2024", "Portland", "6400", "paused", ""],
    ["CUST-001", "  Amelia Hart ", "AMELIA.HART@Example.COM", "2024-01-05", " Austin ", "12400", "active", ""],
    ["CUST-006", "Jordan Blake", "Jordan.Blake@Example.com", "2024-03-03", "  Miami ", "", "active", ""],
    ["CUST-007", "", "sara.lindqvist@example.com", "03/15/2024", "Boston", "9800", "active", ""],
    ["CUST-008", "David Kim", "DAVID.KIM@example.COM", "2024-03-20", "San Jose", "21700", "active", ""],
    [],
    ["CUST-009", "  Grace Muthoni  ", "grace.muthoni@example.com", "Mar 28, 2024", "Denver", "5600", "churned", ""],
    ["CUST-010", "Omar Haddad", "", "2024-04-02", "Austin", "11900", "active", ""],
    ["CUST-011", "Nina Petrova", "nina.petrova@EXAMPLE.com", "09/04/2024", " Seattle", "7300", "paused", ""],
    ["CUST-012", "Chris Donovan", "chris.donovan@example.com", "2024-04-18", "", "8900", "active", ""],
    ["CUST-002", "Marcus Webb", "marcus.webb@example.com", "05/02/2024", "Denver", "8300", "active", ""],
    ["CUST-013", "  Aisha Rahman ", "AISHA.RAHMAN@example.com", "Apr 25, 2024", "Chicago", "", "active", ""],
    ["CUST-014", "Ben Whitaker", "ben.whitaker@example.com", "2024-05-01", "Miami", "13400", "active", ""],
    ["CUST-015", "Sofia Marino", "sofia.marino@example.COM", "06/05/2024", "Portland ", "6700", "active", ""],
    ["CUST-016", "Ken Watanabe", "ken.watanabe@example.com", "2024-05-14", "San Jose", "18900", "paused", ""],
    ["CUST-017", "  Rachel Osei", "Rachel.Osei@Example.Com", "May 21, 2024", "Boston", "10200", "active", ""],
    ["CUST-018", "Lucas Meyer", "", "", "Denver", "4700", "active", ""],
    ["CUST-019", "Hannah Silva", "hannah.silva@example.com", "2024-06-04", "Austin", "", "churned", ""],
    ["CUST-020", "Victor Chen", "VICTOR.CHEN@example.com", "11/06/2024", "Seattle", "14300", "active", ""],
    ["CUST-021", "Emma Larsen", "emma.larsen@example.com", "2024-06-19", " Chicago ", "9100", "active", ""],
    ["CUST-008", "David Kim", "DAVID.KIM@example.COM", "2024-03-20", "San Jose", "21700", "active", ""],
    ["CUST-022", "  Noah Bennett ", "noah.bennett@EXAMPLE.COM", "Jun 26, 2024", "Miami", "6800", "paused", ""],
    ["CUST-023", "Isabella Rossi", "isabella.rossi@example.com", "2024-07-03", "", "11800", "active", ""],
    ["CUST-024", "Ethan Wright", "ethan.wright@example.com", "08/07/2024", "Portland", "7600", "active", ""],
    ["CUST-025", "Maya Patel", "MAYA.PATEL@example.com", "Jul 16, 2024", "San Jose ", "", "active", ""],
    ["CUST-026", "Oliver Grant", "oliver.grant@example.com", "2024-07-24", "Boston", "16500", "active", ""],
    ["CUST-027", "", "", "2024-08-01", "Denver", "5400", "", ""],
    ["CUST-028", "  Zoe Laurent ", "zoe.laurent@example.com", "02/08/2024", "Austin", "8800", "active", ""],
    ["CUST-029", "Samir Kapoor", "Samir.Kapoor@Example.com", "Aug 9, 2024", "Chicago", "12100", "paused", ""],
    ["CUST-030", "Julia Novak", "julia.novak@example.com", "2024-08-16", "Seattle", "9900", "active", ""],
    ["CUST-031", "Ryan Doyle", "ryan.doyle@example.com", "2024-08-22", "Miami", "", "active", ""],
    ["CUST-032", "Laura Bianchi", "LAURA.BIANCHI@example.COM", "27/08/2024", "Portland", "13700", "active", ""],
    ["CUST-033", "Kevin Moss", "kevin.moss@example.com", "2024-09-03", "San Jose", "7200", "churned", ""],
    ["CUST-034", "Tara Singh", "tara.singh@example.com", "Sep 10, 2024", "Boston", "10400", "active", ""],
    ["CUST-035", "Felix Wagner", "felix.wagner@example.com", "2024-09-17", "Denver", "8600", "active", ""],
]


def generate_sample(path: str | Path = "sample_messy_customers.csv") -> Path:
    out = Path(path)
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(HEADERS)
        writer.writerows(ROWS)
    return out


if __name__ == "__main__":
    p = generate_sample()
    non_empty = sum(1 for r in ROWS if r)
    print(f"Wrote {p} ({non_empty} data rows, {len(ROWS) - non_empty} blank row)")
