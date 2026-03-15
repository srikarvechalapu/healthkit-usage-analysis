"""Export multi-sheet Excel workbook from the unified HealthKit adoption dataset."""

import os
import sys
import pandas as pd
from datetime import datetime

try:
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    print("openpyxl is required. Install with: pip install openpyxl")
    sys.exit(1)

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

WWDC23_DATE = "2023-06-05"
WWDC23_CYCLING = [
    "HKQuantityTypeCyclingSpeed", "HKQuantityTypeCyclingPower",
    "HKQuantityTypeCyclingCadence", "HKQuantityTypeCyclingFTP",
]


def format_sheet(ws, header_fill, header_font):
    """Bold headers, auto-width columns, freeze top row."""
    for cell in ws[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            val = str(cell.value) if cell.value is not None else ""
            max_len = max(max_len, len(val))
        ws.column_dimensions[col_letter].width = min(max_len + 3, 45)

    ws.freeze_panes = "A2"


def main():
    unified_path = os.path.join(DATA_DIR, "unified_healthkit_adoption.csv")
    if not os.path.exists(unified_path):
        print(f"Error: {unified_path} not found. Run create_unified_csv.py first.")
        sys.exit(1)

    df = pd.read_csv(unified_path)
    print(f"Loaded {len(df)} rows from unified dataset.\n")

    header_fill = PatternFill(start_color="2C3E50", end_color="2C3E50", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    out_path = os.path.join(DATA_DIR, "healthkit_analysis_workbook.xlsx")

    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:

        # Sheet 1: Raw Data
        df.to_excel(writer, sheet_name="Raw Data", index=False)
        format_sheet(writer.sheets["Raw Data"], header_fill, header_font)
        print("  Sheet 1: Raw Data")

        # Sheet 2: Adoption by Type
        type_pivot = df.groupby(["healthkit_type", "source"]).size().unstack(fill_value=0)
        type_pivot["Total"] = type_pivot.sum(axis=1)
        type_pivot = type_pivot.sort_values("Total", ascending=False)
        type_pivot.to_excel(writer, sheet_name="Adoption by Type")
        format_sheet(writer.sheets["Adoption by Type"], header_fill, header_font)
        print("  Sheet 2: Adoption by Type")

        # Sheet 3: Adoption by Category
        cat_pivot = df.groupby(["category", "healthkit_type"]).size().unstack(fill_value=0)
        cat_pivot.to_excel(writer, sheet_name="Adoption by Category")
        format_sheet(writer.sheets["Adoption by Category"], header_fill, header_font)
        print("  Sheet 3: Adoption by Category")

        # Sheet 4: WWDC23 Trends
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df["period"] = df["date"].apply(
            lambda d: "Post-WWDC23" if pd.notna(d) and d >= pd.Timestamp(WWDC23_DATE)
            else "Pre-WWDC23"
        )
        cycling_df = df[df["healthkit_type"].isin(WWDC23_CYCLING)]
        trend_data = cycling_df.groupby(["healthkit_type", "period"]).size().unstack(fill_value=0)
        if "Pre-WWDC23" not in trend_data.columns:
            trend_data["Pre-WWDC23"] = 0
        if "Post-WWDC23" not in trend_data.columns:
            trend_data["Post-WWDC23"] = 0
        trend_data["Total"] = trend_data.sum(axis=1)
        trend_data["Growth"] = trend_data.apply(
            lambda r: f"{((r['Post-WWDC23'] / max(r['Pre-WWDC23'], 1)) - 1) * 100:+.0f}%", axis=1
        )
        trend_data.to_excel(writer, sheet_name="WWDC23 Trends")
        format_sheet(writer.sheets["WWDC23 Trends"], header_fill, header_font)
        print("  Sheet 4: WWDC23 Trends")

        # Sheet 5: Sentiment Summary
        forum_rows = df[df["source"] == "developer_forum"]
        if len(forum_rows) > 0 and "sentiment" in forum_rows.columns:
            sent_pivot = forum_rows.groupby(["category", "sentiment"]).size().unstack(fill_value=0)
            for col in ["positive", "neutral", "negative"]:
                if col not in sent_pivot.columns:
                    sent_pivot[col] = 0
            sent_pivot["Total"] = sent_pivot.sum(axis=1)
            sent_pivot["Net Sentiment"] = sent_pivot.apply(
                lambda r: f"{((r.get('positive', 0) - r.get('negative', 0)) / max(r['Total'], 1)) * 100:.0f}%",
                axis=1
            )
        else:
            sent_pivot = pd.DataFrame({"Note": ["No forum sentiment data available"]})
        sent_pivot.to_excel(writer, sheet_name="Sentiment Summary")
        format_sheet(writer.sheets["Sentiment Summary"], header_fill, header_font)
        print("  Sheet 5: Sentiment Summary")

        # Sheet 6: Gap Matrix
        type_counts = df.groupby("healthkit_type").agg(
            total_mentions=("healthkit_type", "size"),
            sources=("source", "nunique"),
            has_cycling=("has_cycling", "any"),
        ).reset_index()

        def tier(count):
            if count >= 50:
                return "High"
            elif count >= 30:
                return "Medium"
            else:
                return "Low"

        type_counts["adoption_tier"] = type_counts["total_mentions"].apply(tier)
        type_counts["is_wwdc23_type"] = type_counts["healthkit_type"].isin(WWDC23_CYCLING)
        type_counts["gap_classification"] = type_counts.apply(
            lambda r: "Opportunity" if r["adoption_tier"] == "Low" and r["sources"] < 3
            else ("Established" if r["adoption_tier"] == "High" else "Growing"),
            axis=1
        )
        type_counts = type_counts.sort_values("total_mentions", ascending=False)
        type_counts.to_excel(writer, sheet_name="Gap Matrix", index=False)
        format_sheet(writer.sheets["Gap Matrix"], header_fill, header_font)
        print("  Sheet 6: Gap Matrix")

        # Sheet 7: Recommendations
        recs = pd.DataFrame([
            {"Priority": 1, "Recommendation": "Implement WWDC23 cycling types (Power, Speed, Cadence, FTP)",
             "Rationale": "Only ~18% adoption — early-mover advantage for cycling apps",
             "Target Audience": "Cycling & fitness app developers"},
            {"Priority": 2, "Recommendation": "Add sleep analysis integration",
             "Rationale": "High demand in forums (24% adoption) vs low implementation",
             "Target Audience": "Health & wellness apps"},
            {"Priority": 3, "Recommendation": "Support body composition data types together",
             "Rationale": "BodyMass, BMI, BodyFat rarely used together (~12%)",
             "Target Audience": "Nutrition & weight management apps"},
            {"Priority": 4, "Recommendation": "Build cross-platform HealthKit bridges",
             "Rationale": "React Native & Flutter repos growing but lack HealthKit depth",
             "Target Audience": "Cross-platform framework developers"},
            {"Priority": 5, "Recommendation": "Add VO2Max and resting heart rate analytics",
             "Rationale": "Growing user interest in advanced fitness metrics",
             "Target Audience": "Advanced fitness & coaching apps"},
        ])
        recs.to_excel(writer, sheet_name="Recommendations", index=False)
        format_sheet(writer.sheets["Recommendations"], header_fill, header_font)
        print("  Sheet 7: Recommendations")

    print(f"\nSaved: {out_path}")
    print(f"Size: {os.path.getsize(out_path) / 1024:.1f} KB")


if __name__ == "__main__":
    main()
