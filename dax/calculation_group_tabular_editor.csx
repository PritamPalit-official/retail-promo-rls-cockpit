// Tabular Editor 2 C# Script: Create Enterprise Metric Switcher Calculation Group
// Usage: Tabular Editor -> Advanced Scripting -> Execute on Power BI Desktop Model

var calcGroupName = "Metric Switcher";
if (Model.Tables.Contains(calcGroupName))
{
    Model.Tables[calcGroupName].Delete();
}

var cg = Model.AddCalculationGroup(calcGroupName);
cg.Description = "Dynamic KPI Calculation Group switching Net Revenue, Gross Margin, and Margin %";

var itemNetRev = cg.AddCalculationItem("Net Revenue (INR)", "CALCULATE([Net Revenue], SELECTEDMEASURE())");
itemNetRev.FormatStringExpression = "\"₹#,##0\"";
itemNetRev.Ordinal = 0;

var itemMargin = cg.AddCalculationItem("Gross Margin (INR)", "CALCULATE([Gross Margin], SELECTEDMEASURE())");
itemMargin.FormatStringExpression = "\"₹#,##0\"";
itemMargin.Ordinal = 1;

var itemMarginPct = cg.AddCalculationItem("Margin %", "DIVIDE([Gross Margin], [Net Revenue], 0)");
itemMarginPct.FormatStringExpression = "\"0.00%\"";
itemMarginPct.Ordinal = 2;

var itemErosion = cg.AddCalculationItem("Margin vs Baseline", "[Promo Margin vs Baseline]");
itemErosion.FormatStringExpression = "\"+₹#,##0;-₹#,##0;₹0\"";
itemErosion.Ordinal = 3;
