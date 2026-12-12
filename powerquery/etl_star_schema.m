// Power Query (M) ETL Script for Retail Star Schema
// Best Practice: Stage raw sources with Enable Load = FALSE; apply Currency.Type and Int64.Type early for query folding.

// 1. FactSales Query
let
    Source = Csv.Document(File.Contents("data/export/FactSales.csv"), [Delimiter=",", Columns=9, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedFact = Table.TransformColumnTypes(
        PromotedHeaders,
        {
            {"SalesKey", Int64.Type},
            {"DateKey", Int64.Type},
            {"ProductKey", Int64.Type},
            {"StoreKey", Int64.Type},
            {"PromotionKey", Int64.Type},
            {"UnitsSold", Int64.Type},
            {"UnitPrice", Currency.Type},
            {"UnitCost", Currency.Type},
            {"DiscountAmt", Currency.Type}
        }
    )
in
    TypedFact

// 2. DimStore Query (Clean Region names for single-direction RLS bridge from DimSecurityMap)
let
    Source = Csv.Document(File.Contents("data/export/DimStore.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedStore = Table.TransformColumnTypes(
        PromotedHeaders,
        {
            {"StoreKey", Int64.Type},
            {"StoreCode", type text},
            {"StoreType", type text},
            {"City", type text},
            {"Region", type text}
        }
    ),
    TrimmedRegion = Table.TransformColumns(TypedStore, {{"Region", Text.Trim, type text}, {"City", Text.Trim, type text}})
in
    TrimmedRegion

// 3. DimPromotion Query (Standardize PromoType & DiscountPct)
let
    Source = Csv.Document(File.Contents("data/export/DimPromotion.csv"), [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedPromo = Table.TransformColumnTypes(
        PromotedHeaders,
        {
            {"PromotionKey", Int64.Type},
            {"PromoCode", type text},
            {"PromoType", type text},
            {"DiscountPct", Percentage.Type}
        }
    )
in
    TypedPromo
