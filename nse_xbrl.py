"""Read NSE and BSE Ind AS results filed as XBRL (.xml). Used by nse.py.

Every tag is placed on the line of the NSE form that it feeds, so XBRL and page filings share one set of
labels, checks and names. Amounts are plain INR. Nothing is inferred except the points listed in `issues`.
"""
from datetime import date
from decimal import Decimal
import re
from lxml import etree

XBRLI, DIM = '{http://www.xbrl.org/2003/instance}', '{http://xbrl.org/2006/xbrldi}'
NUMBER = re.compile(r'-?\d+(?:\.\d+)?')

# One line per form line. Indentation is the section. "= Tag" holds the amount. "+ Tag" marks where the
# company's own described lines go. A second tag after "|" is an older spelling of the same item.
LAYOUT = '''
[income]
Income
 Revenue from operations = RevenueFromOperations
 Other income = OtherIncome
Total income = Income
Expenses
 Cost of materials consumed = CostOfMaterialsConsumed
 Purchases of stock-in-trade = PurchasesOfStockInTrade
 Changes in inventories of finished goods, work-in-progress and stock-in-trade = ChangesInInventoriesOfFinishedGoodsWorkInProgressAndStockInTrade
 Employee benefit expense = EmployeeBenefitExpense
 Finance costs = FinanceCosts
 Depreciation, depletion and amortisation expense = DepreciationDepletionAndAmortisationExpense
 Other Expenses + OtherExpenses
 Total other expenses = OtherExpenses
Total expenses = Expenses
Total profit before exceptional items and tax = ProfitBeforeExceptionalItemsAndTax
Exceptional items = ExceptionalItemsBeforeTax
Total profit before tax = ProfitBeforeTax
Tax expense
 Current tax = CurrentTax
 Deferred tax = DeferredTax
Total tax expenses = TaxExpense
Net movement in regulatory deferral account balances related to profit or loss and the related deferred tax movement = NetMovementInRegulatoryDeferralAccountBalancesRelatedToProfitOrLossAndTheRelatedDeferredTaxMovement
Net Profit Loss for the period from continuing operations = ProfitLossForPeriodFromContinuingOperations
Profit (loss) from discontinued operations before tax = ProfitLossFromDiscontinuedOperationsBeforeTax
Tax expense of discontinued operations = TaxExpenseOfDiscontinuedOperations
Net profit (loss) from discontinued operation after tax = ProfitLossFromDiscontinuedOperationsAfterTax
Share of profit (loss) of associates and joint ventures accounted for using equity method = ShareOfProfitLossOfAssociatesAndJointVenturesAccountedForUsingEquityMethod
Total profit (loss) for period = ProfitLossForPeriod
Other comprehensive income net of taxes = OtherComprehensiveIncomeNetOfTaxes
Total Comprehensive Income for the period = ComprehensiveIncomeForThePeriod
Total profit or loss, attributable to
 Profit or loss, attributable to owners of parent = ProfitOrLossAttributableToOwnersOfParent
 Total profit or loss, attributable to non-controlling interests = ProfitOrLossAttributableToNonControllingInterests
Total Comprehensive income for the period attributable to
 Comprehensive income for the period attributable to owners of parent = ComprehensiveIncomeForThePeriodAttributableToOwnersOfParent
 Total comprehensive income for the period attributable to owners of parent non-controlling interests = ComprehensiveIncomeForThePeriodAttributableToOwnersOfParentNonControllingInterests
Details of equity share capital
 Paid-up equity share capital = PaidUpValueOfEquityShareCapital
 Face value of equity share capital = FaceValueOfEquityShareCapital
Details of debt securities
Reserves excluding revaluation reserve = ReserveExcludingRevaluationReserves
Earnings per share
 Earnings per equity share for continuing operations
  Basic earnings (loss) per share from continuing operations = BasicEarningsLossPerShareFromContinuingOperations
  Diluted earnings (loss) per share from continuing operations = DilutedEarningsLossPerShareFromContinuingOperations
 Earnings per equity share for discontinued operations
  Basic earnings (loss) per share from discontinued operations = BasicEarningsLossPerShareFromDiscontinuedOperations
  Diluted earnings (loss) per share from discontinued operations = DilutedEarningsLossPerShareFromDiscontinuedOperations
 Earnings per equity share
  Basic earnings (loss) per share from continuing and discontinued operations = BasicEarningsLossPerShareFromContinuingAndDiscontinuedOperations
  Diluted earnings (loss) per share from continuing and discontinued operations = DilutedEarningsLossPerShareFromContinuingAndDiscontinuedOperations
Debt equity ratio = DebtEquityRatio
Debt service coverage ratio = DebtServiceCoverageRatio
Interest service coverage ratio = InterestServiceCoverageRatio
[balance]
Assets
 Non-current assets
  Property, plant and equipment = PropertyPlantAndEquipment
  Capital work-in-progress = CapitalWorkInProgress
  Investment property = InvestmentProperty
  Goodwill = Goodwill
  Other intangible assets = OtherIntangibleAssets
  Intangible assets under development = IntangibleAssetsUnderDevelopment
  Biological assets other than bearer plants = BiologicalAssetsOtherThanBearerPlants
  Investments accounted for using equity method = InvestmentsAccountedForUsingEquityMethod
  Non-current financial assets
   Non-current investments = NoncurrentInvestments
   Trade receivables, non-current = TradeReceivablesNoncurrent
   Loans, non-current = LoansNoncurrent
   Other non-current financial assets + OtherNoncurrentFinancialAssets
   Total of other non-current financial assets = OtherNoncurrentFinancialAssets
  Total non-current financial assets = NoncurrentFinancialAssets
  Deferred tax assets (net) = DeferredTaxAssetsNet
  Other non-current assets + OtherNoncurrentAssets
  Total of other non-current assets = OtherNoncurrentAssets
 Total non-current assets = NoncurrentAssets
 Current assets
  Inventories = Inventories
  Current financial asset
   Current investments = CurrentInvestments
   Trade receivables, current = TradeReceivablesCurrent
   Cash and cash equivalents = CashAndCashEquivalents
   Bank balance other than cash and cash equivalents = BankBalanceOtherThanCashAndCashEquivalents
   Loans, current = LoansCurrent
   Other current financial assets + OtherCurrentFinancialAssets
   Total of other current financial assets = OtherCurrentFinancialAssets
  Total current financial assets = CurrentFinancialAssets
  Current tax assets (net) = CurrentTaxAssets
  Other current assets + OtherCurrentAssets
  Total of other current assets = OtherCurrentAssets
 Total current assets = CurrentAssets
 Non-current assets classified as held for sale = NoncurrentAssetsClassifiedAsHeldForSale
 Regulatory deferral account debit balances and related deferred tax Assets = RegulatoryDeferralAccountDebitBalancesAndRelatedDeferredTaxAssets
Total assets = Assets
Equity and liabilities
 Equity
  Equity share capital = EquityShareCapital
  Other equity = OtherEquity
  Total equity attributable to owners of parent = EquityAttributableToOwnersOfParent
  Non controlling interest = NonControllingInterest
 Total equity = Equity
 Liabilities
  Non-current liabilities
   Non-current financial liabilities
    Borrowings, non-current = BorrowingsNoncurrent
    Trade payables, non-current
     (A) Total outstanding dues of micro enterprises and small enterprises = TotalOutstandingDuesOfMicroEnterpriseAndSmallEnterpriseNoncurrent
     (B) Total outstanding dues of creditors other than micro enterprises and small enterprises = TotalOutstandingDuesOfCreditorsOtherThanMicroEnterpriseAndSmallEnterpriseNoncurrent
    Total Trade payable = TradePayablesNoncurrent
    Other non-current financial liabilities + OtherNoncurrentFinancialLiabilities
    Total of other non-current financial liabilities = OtherNoncurrentFinancialLiabilities
   Total non-current financial liabilities = NoncurrentFinancialLiabilities
   Provisions, non-current = ProvisionsNoncurrent
   Deferred tax liabilities (net) = DeferredTaxLiabilitiesNet
   Deferred government grants, Non-current = DeferredGovernmentGrantsNoncurrent
   Other non-current liabilities + OtherNoncurrentLiabilities
   Total of other non-current liabilities = OtherNoncurrentLiabilities
  Total non-current liabilities = NoncurrentLiabilities
  Current liabilities
   Current financial liabilities
    Borrowings, current = BorrowingsCurrent
    Trade payables, current
     (A) Total outstanding dues of micro enterprises and small enterprises = TotalOutstandingDuesOfMicroEnterpriseAndSmallEnterpriseCurrent
     (B) Total outstanding dues of creditors other than micro enterprises and small enterprises = TotalOutstandingDuesOfCreditorsOtherThanMicroEnterpriseAndSmallEnterpriseCurrent
    Total Trade payable = TradePayablesCurrent
    Other current financial liabilities + OtherCurrentFinancialLiabilities
    Total of other current financial liabilities = OtherCurrentFinancialLiabilities
   Total current financial liabilities = CurrentFinancialLiabilities
   Other current liabilities + OtherCurrentLiabilities
   Total of other current liabilities = OtherCurrentLiabilities
   Provisions, current = ProvisionsCurrent
   Current tax liabilities (Net) = CurrentTaxLiabilities
   Deferred government grants, Current = DeferredGovernmentGrantsCurrent
  Total current liabilities = CurrentLiabilities
  Liabilities directly associated with assets in disposal group classified as held for sale = LiabilitiesDirectlyAssociatedWithAssetsInDisposalGroupClassifiedAsHeldForSale
  Regulatory deferral account credit balances and related deferred tax liability = RegulatoryDeferralAccountCreditBalancesAndRelatedDeferredTaxLiability
 Total liabilities = Liabilities
 Total equity and liabilites = EquityAndLiabilities
[cash]
Statement of cash flows
 Cash flows from used in operating activities
  Profit before tax = ProfitBeforeTax
  Adjustments for reconcile profit (loss)
   Adjustments for finance costs = AdjustmentsForFinanceCosts
   Adjustments for decrease (increase) in inventories = AdjustmentsForDecreaseIncreaseInInventories
   Adjustments for decrease (increase) in trade receivables, current = AdjustmentsForDecreaseIncreaseInTradeReceivablesCurrent
   Adjustments for decrease (increase) in trade receivables, non-current = AdjustmentsForDecreaseIncreaseInTradeReceivablesNoncurrent
   Adjustments for decrease (increase) in other current assets = AdjustmentsForDecreaseIncreaseInOtherCurrentAssets
   Adjustments for decrease (increase) in other non-current assets = AdjustmentsForDecreaseIncreaseInOtherNoncurrentAssets
   Adjustments for other financial assets, non-current = AdjustmentsForOtherFinancialAssetsNoncurrent
   Adjustments for other financial assets, current = AdjustmentsForOtherFinancialAssetsCurrent
   Adjustments for other bank balances = AdjustmentsForOtherBankBalances
   Adjustments for increase (decrease) in trade payables, current = AdjustmentsForIncreaseDecreaseInTradePayablesCurrent
   Adjustments for increase (decrease) in trade payables, non-current = AdjustmentsForIncreaseDecreaseInTradePayablesNoncurrent
   Adjustments for increase (decrease) in other current liabilities = AdjustmentsForIncreaseDecreaseInOtherCurrentLiabilities
   Adjustments for increase (decrease) in other non-current liabilities = AdjustmentsForIncreaseDecreaseInOtherNoncurrentLiabilities
   Adjustments for depreciation and amortisation expense = AdjustmentsForDepreciationAndAmortisationExpense
   Adjustments for impairment loss reversal of impairment loss recognised in profit or loss = AdjustmentsForImpairmentLossReversalOfImpairmentLossRecognisedInProfitOrLoss
   Adjustments for provisions, current = AdjustmentsForProvisionsCurrent
   Adjustments for provisions, non-current = AdjustmentsForProvisionsNoncurrent
   Adjustments for other financial liabilities, current = AdjustmentsForOtherFinancialLiabilitiesCurrent
   Adjustments for other financial liabilities, non-current = AdjustmentsForOtherFinancialLiabilitiesNoncurrent
   Adjustments for unrealised foreign exchange losses gains = AdjustmentsForUnrealisedForeignExchangeLossesGains
   Adjustments for dividend income = AdjustmentsForDividendIncome
   Adjustments for interest income = AdjustmentsForInterestIncome
   Adjustments for share-based payments = AdjustmentsForSharebasedPayments
   Adjustments for fair value losses (gains) = AdjustmentsForFairValueGainsLosses
   Adjustments for undistributed profits of associates = AdjustmentsForUndistributedProfitsOfAssociates
   Other adjustments for which cash effects are investing or financing cash flow = OtherAdjustmentsForWhichCashEffectsAreInvestingOrFinancingCashFlow
   Other adjustments to reconcile profit (loss) = OtherAdjustmentsToReconcileProfitLoss
   Other adjustments for non-cash items = OtherAdjustmentsForNoncashItems
   Share of profit and loss from partnership firm or association of persons or limited liability partnerships = ShareOfProfitAndLossFromPartnershipFirmOrAssociationOfPersonsOrLimitedLiabilityPartnerships
  Total adjustments for reconcile profit (loss) = AdjustmentsForReconcileProfitLoss
  Net cash flows from (used in) operations = CashFlowsFromUsedInOperations
  Dividends received = DividendsReceivedClassifiedAsOperatingActivities
  Interest paid = InterestPaidClassifiedAsOperatingActivities
  Interest received = InterestReceivedClassifiedAsOperatingActivities
  Income taxes paid (refund) = IncomeTaxesPaidRefundClassifiedAsOperatingActivities
  Other inflows (outflows) of cash = OtherInflowsOutflowsOfCashClassifiedAsOperatingActivities
 Net cash flows from (used in) operating activities = CashFlowsFromUsedInOperatingActivities
 Cash flows from used in investing activities
  Cash flows from losing control of subsidiaries or other businesses = CashFlowsFromLosingControlOfSubsidiariesOrOtherBusinessesClassifiedAsInvestingActivities
  Cash flows used in obtaining control of subsidiaries or other businesses = CashFlowsUsedInObtainingControlOfSubsidiariesOrOtherBusinessesClassifiedAsInvestingActivities
  Other cash receipts from sales of equity or debt instruments of other entities = OtherCashReceiptsFromSalesOfEquityOrDebtInstrumentsOfOtherEntitiesClassifiedAsInvestingActivities
  Other cash payments to acquire equity or debt instruments of other entities = OtherCashPaymentsToAcquireEquityOrDebtInstrumentsOfOtherEntitiesClassifiedAsInvestingActivities
  Other cash receipts from sales of interests in joint ventures = OtherCashReceiptsFromSalesOfInterestsInJointVenturesClassifiedAsInvestingActivities
  Other cash payments to acquire interests in joint ventures = OtherCashPaymentsToAcquireInterestsInJointVenturesClassifiedAsInvestingActivities
  Cash receipts from share of profits of partnership firm or association of persons or limited liability partnerships = CashReceiptsFromShareOfProfitsOfPartnershipFirmOrAssociationOfPersonsOrLimitedLiabilityPartnerships
  Cash payment for investment in partnership firm or association of persons or limited liability partnerships = CashPaymentForInvestmentInPartnershipFirmOrAssociationOfPersonsOrLimitedLiabilityPartnerships
  Proceeds from sales of property, plant and equipment = ProceedsFromSalesOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities
  Purchase of property, plant and equipment = PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities
  Proceeds from sales of investment property = ProceedsFromSalesOfInvestmentPropertyClassifiedAsInvestingActivities
  Purchase of investment property = PurchaseOfInvestmentPropertyClassifiedAsInvestingActivities
  Proceeds from sales of intangible assets = ProceedsFromSalesOfIntangibleAssetsClassifiedAsInvestingActivities
  Purchase of intangible assets = PurchaseOfIntangibleAssetsClassifiedAsInvestingActivities
  Proceeds from sales of intangible assets under development = ProceedsFromSalesOfIntangibleAssetsUnderDevelopment
  Purchase of intangible assets under development = PurchaseOfIntangibleAssetsUnderDevelopment
  Proceeds from sales of goodwill = ProceedsFromSalesOfGoodwillClassifiedAsInvestingActivities
  Purchase of goodwill = PurchaseOfGoodwillClassifiedAsInvestingActivities
  Proceeds from biological assets other than bearer plants = ProceedsFromBiologicalAssetsOtherThanBearerPlantsClassifiedAsInvestingActivities
  Purchase of biological assets other than bearer plants = PurchaseOfBiologicalAssetsOtherThanBearerPlantsClassifiedAsInvestingActivities
  Proceeds from government grants = ProceedsFromGovernmentGrantsClassifiedAsInvestingActivities
  Proceeds from sales of other long-term assets = ProceedsFromSalesOfOtherLongTermAssetsClassifiedAsInvestingActivities
  Purchase of other long-term assets = PurchaseOfOtherLongTermAssetsClassifiedAsInvestingActivities
  Cash advances and loans made to other parties = CashAdvancesAndLoansMadeToOtherPartiesClassifiedAsInvestingActivities
  Cash receipts from repayment of advances and loans made to other parties = CashReceiptsFromRepaymentOfAdvancesAndLoansMadeToOtherPartiesClassifiedAsInvestingActivities
  Cash payments for future contracts, forward contracts, option contracts and swap contracts = CashPaymentsForFutureContractsForwardContractsOptionContractsAndSwapContractsClassifiedAsInvestingActivities
  Cash receipts from future contracts, forward contracts, option contracts and swap contracts = CashReceiptsFromFutureContractsForwardContractsOptionContractsAndSwapContractsClassifiedAsInvestingActivities
  Dividends received = DividendsReceivedClassifiedAsInvestingActivities
  Interest received = InterestReceivedClassifiedAsInvestingActivities
  Income taxes paid (refund) = IncomeTaxesPaidRefundClassifiedAsInvestingActivities
  Other inflows (outflows) of cash = OtherInflowsOutflowsOfCashClassifiedAsInvestingActivities
 Net cash flows from (used in) investing activities = CashFlowsFromUsedInInvestingActivities
 Cash flows from used in financing activities
  Proceeds from changes in ownership interests in subsidiaries = ProceedsFromChangesInOwnershipInterestsInSubsidiaries
  Payments from changes in ownership interests in subsidiaries = PaymentsFromChangesInOwnershipInterestsInSubsidiaries
  Proceeds from issuing shares = ProceedsFromIssuingSharesClassifiedAsFinancingActivities
  Proceeds from issuing other equity instruments = ProceedsFromIssuingOtherEquityInstruments
  Payments to acquire or redeem entity's shares = PaymentsToAcquireOrRedeemEntitysShares
  Payments of other equity instruments = PaymentsOfOtherEquityInstruments
  Proceeds from exercise of stock options = ProceedsFromExerciseOfStockOptions
  Proceeds from issuing debentures notes bonds etc = ProceedsFromIssuingDebenturesNotesBondsEtc
  Proceeds from borrowings = ProceedsFromBorrowingsClassifiedAsFinancingActivities
  Repayments of borrowings = RepaymentsOfBorrowingsClassifiedAsFinancingActivities
  Payments of finance lease liabilities = PaymentsOfFinanceLeaseLiabilitiesClassifiedAsFinancingActivities
  Payments of lease liabilities = PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities
  Dividends paid = DividendsPaidClassifiedAsFinancingActivities
  Interest paid = InterestPaidClassifiedAsFinancingActivities
  Income taxes paid (refund) = IncomeTaxesPaidRefundClassifiedAsFinancingActivities
  Other inflows (outflows) of cash = OtherInflowsOutflowsOfCashClassifiedAsFinancingActivities
 Net cash flows from (used in) financing activities = CashFlowsFromUsedInFinancingActivities
 Net increase (decrease) in cash and cash equivalents before effect of exchange rate changes = IncreaseDecreaseInCashAndCashEquivalentsBeforeEffectOfExchangeRateChanges
 Effect of exchange rate changes on cash and cash equivalents
  Effect of exchange rate changes on cash and cash equivalents = EffectOfExchangeRateChangesOnCashAndCashEquivalents
 Net increase (decrease) in cash and cash equivalents = IncreaseDecreaseInCashAndCashEquivalents
 Cash and cash equivalents cash flow statement at beginning of period = CashAndCashEquivalentsCashFlowStatement
 Cash and cash equivalents cash flow statement at end of period = CashAndCashEquivalentsCashFlowStatement
[oci]
Other comprehensive income [Abstract]
 Amount of items that will not be reclassified to profit and loss + AmountOfItemThatWillNotBeReclassifiedToProfitAndLoss
 Total Amount of items that will not be reclassified to profit and loss = AmountOfItemThatWillNotBeReclassifiedToProfitAndLoss
 Income tax relating to items that will not be reclassified to profit or loss = IncomeTaxRelatingToItemsThatWillNotBeReclassifiedToProfitOrLoss|IncomeTaxRelatingToItmesThatWillNotBeReclassifiedToProfitOrLoss
 Amount of items that will be reclassified to profit and loss + AmountOfItemThatWillBeReclassifiedToProfitAndLoss
 Total Amount of items that will be reclassified to profit and loss = AmountOfItemThatWillBeReclassifiedToProfitAndLoss
 Income tax relating to items that will be reclassified to profit or loss = IncomeTaxRelatingToItemsThatWillBeReclassifiedToProfitOrLoss|IncomeTaxRelatingToItmesThatWillBeReclassifiedToProfitOrLoss
 Total Other comprehensive income = OtherComprehensiveIncome
[segments]
Segment Revenue (Income)
 (net sale/income from each segment should be disclosed) + SegmentRevenue
  Total Segment Revenue = SegmentRevenue
  Less: Inter segment revenue = InterSegmentRevenue
  Revenue from operations = SegmentRevenueFromOperations
Segment Result
 Profit (+) / Loss (-) before tax and interest from each segment + SegmentProfitLossBeforeTaxAndFinanceCosts
  Total Profit before tax = SegmentProfitLossBeforeTaxAndFinanceCosts
  i. Finance cost = SegmentFinanceCosts
  ii. Other Unallocable Expenditure net off Unallocable income = OtherUnallocableExpenditureNetOffUnAllocableIncome
  Profit before tax = SegmentProfitBeforeTax
(Segment Asset - Segment Liabilities)
 Segment Asset + SegmentAssets
 Total Segment Asset = SegmentAssets
 Un-allocable Assets = UnAllocableAssets
 Net Segment Asset = NetSegmentAssets
Segment Liabilities
 Segment Liabilities + SegmentLiabilities
 Total Segment Liabilities = SegmentLiabilities
 Un-allocable Liabilities = UnAllocableLiabilities
Net Segment Liabilities = NetSegmentLiabilities'''


class FilingError(ValueError):
    """The document cannot be read as a supported NSE filing."""


def layout():
    """[(statement, path, label, tags, own-line tag)]"""
    out, stack, statement = [], [], None
    for raw in LAYOUT.strip('\n').split('\n'):
        if raw.startswith('['):
            statement, stack = raw.strip('[]'), []
            continue
        level = len(raw)-len(raw.lstrip())
        label, own = (raw.strip().split(' + ')+[None])[:2]
        label, tags = (label.split(' = ')+[None])[:2]
        del stack[level:]
        out.append((statement, tuple(stack), label, tags.split('|') if tags else None, own))
        if not tags: stack.append(label)
    return out


FORM = layout()
KNOWN = {t for row in FORM for t in [*(row[3] or []), *([row[4]] if row[4] else [])]}
OPENING, CLOSING = ('Cash and cash equivalents cash flow statement at '+x for x in ('beginning of period', 'end of period'))
CASH_BALANCE = 'CashAndCashEquivalentsCashFlowStatement'
DESCRIPTION = {'AmountOfItemThatWillNotBeReclassifiedToProfitAndLoss': 'DescriptionOfItemThatWillNotBeReclassifiedToProfitAndLoss',
               'AmountOfItemThatWillBeReclassifiedToProfitAndLoss': 'DescriptionOfItemThatWillBeReclassifiedToProfitAndLoss',
               **{t: 'DescriptionOfReportableSegment' for t in ('SegmentRevenue', 'SegmentProfitLossBeforeTaxAndFinanceCosts',
                                                                'SegmentAssets', 'SegmentLiabilities')}}
STOCK = {'SegmentAssets', 'UnAllocableAssets', 'NetSegmentAssets', 'SegmentLiabilities', 'UnAllocableLiabilities', 'NetSegmentLiabilities'}
# A statement counts as filed only when this tag is present.
ANCHOR = dict(income='RevenueFromOperations', balance='Assets', cash='CashFlowsFromUsedInOperatingActivities')


def iso(value):
    try: return date.fromisoformat(value)
    except ValueError: raise FilingError(f'Unreadable date: {value[:40]!r}') from None


def is_xbrl(content):
    return b'http://www.xbrl.org/2003/instance' in content[:4096]


def load(content):
    """Return (contexts, facts). contexts: id -> (start, end, members)."""
    try:
        root = etree.fromstring(content, etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False))
    except etree.XMLSyntaxError:
        raise FilingError('Not a readable XBRL file') from None
    if root.getroottree().docinfo.doctype: raise FilingError('XBRL files with a DOCTYPE are not accepted')
    if root.tag != XBRLI+'xbrl': raise FilingError('Not an XBRL results file')
    units = {u.get('id'): [m.text.strip() for m in u.iter(XBRLI+'measure')] for u in root.iter(XBRLI+'unit')}
    contexts = {}
    for c in root.iter(XBRLI+'context'):
        at = lambda tag: next((e.text.strip() for e in c.iter(XBRLI+tag)), None)
        members = tuple(m.get('dimension').split(':')[-1] for m in c.iter(DIM+'explicitMember', DIM+'typedMember'))
        contexts[c.get('id')] = (at('startDate'), at('endDate') or at('instant'), members)
    facts = []
    for e in root:
        if not isinstance(e.tag, str) or not e.get('contextRef'): continue
        unit, value = e.get('unitRef'), (e.text or '').strip()
        if unit:
            if units.get(unit, [''])[0] not in ('iso4217:INR', 'xbrli:pure', 'xbrli:shares'): raise FilingError(f'Unsupported unit: {unit}')
            if value and not NUMBER.fullmatch(value): raise FilingError(f'Unreadable amount: {value[:40]!r}')
        facts.append((etree.QName(e).localname, e.get('contextRef'), unit, value))
    return contexts, facts


def parse(content):
    """Return dict(info, tables, step, issues). tables: statement -> dict(rows, periods). Raises instead of guessing."""
    contexts, facts = load(content)
    amount, words, cash_balances, issues = {}, {}, [], []
    for tag, ctx, unit, value in facts:
        # Related party disclosures share these files but are not part of the statements. They can repeat a context, so they are left out.
        if 'RelatedPart' in tag or 'RelatedPart' in ctx: continue
        if tag == CASH_BALANCE and unit:
            cash_balances.append((ctx, value))
            continue
        target = amount if unit else words
        if target.setdefault((tag, ctx), value) != value: raise FilingError(f'{tag}: two values for {ctx}')
    info = lambda *tags: next((words[(t, 'OneD')] for t in tags if words.get((t, 'OneD'))), None)
    if not any((ANCHOR['income'], c) in amount for c in ('OneD', 'FourD')): raise FilingError('Not an Ind AS results file with revenue from operations')
    if info('DescriptionOfPresentationCurrency') != 'INR': raise FilingError('Presentation currency is not INR')

    # Files before 2025 give wrong context dates or none. The company also states each column's period as a fact.
    columns, relabelled = {}, False
    for ctx in ('OneD', 'FourD'):
        if (ANCHOR['income'], ctx) not in amount: continue
        stated = [words.get((f'DateOf{x}OfReportingPeriod', ctx)) for x in ('Start', 'End')]
        if not all(stated): raise FilingError('Missing reporting period')
        columns[ctx] = tuple(map(iso, stated))
        relabelled |= contexts.get(ctx, (None, None))[:2] != tuple(stated)
    if relabelled: issues.append('Column dates in this file\'s XBRL contexts are missing or wrong. The reporting periods stated by the company are used.')
    if len({e for _, e in columns.values()}) != 1: raise FilingError('Columns have mismatched period ends')
    ytd = 'FourD' if 'FourD' in columns else 'OneD'
    (start, end), names = columns[ytd], list(columns)
    if 'FourD' in columns and columns['OneD'] != columns['FourD'] and (end-columns['OneD'][0]).days > 100:
        issues.append(f'The first column is labelled {columns["OneD"][0]} to {end}, which is longer than a quarter. It may hold the last quarter only. Confirm before use.')
    if 'OneI' in contexts and contexts['OneI'][1] != str(end): raise FilingError('Balance date does not match the reporting period')

    def column_of(ctx):
        """Column for a company's own line. Older ids name their column. Newer ones carry correct dates."""
        if ctx.startswith('I_') or ctx.endswith('I'): return ytd
        if ctx.startswith('Four'): return 'FourD'
        if ctx.startswith('One'): return 'OneD'
        return next((c for c in names if tuple(map(str, columns[c])) == contexts[ctx][:2]), None)

    # One date, one share capital and one face value. When the columns disagree, neither can be trusted.
    for tag, what in (('FaceValueOfEquityShareCapital', 'face value per share'), ('PaidUpValueOfEquityShareCapital', 'paid-up share capital')):
        stated = [amount[(tag, c)] for c in names if amount.get((tag, c))]
        if len({Decimal(v) for v in stated}) > 1:
            issues.append(f'The filing gives two amounts for {what}: ₹{" and ₹".join(stated)}. It was left blank.')
            for c in names: amount.pop((tag, c), None)

    own = {}
    for (tag, ctx), value in amount.items():
        if ctx not in contexts or not contexts[ctx][2]: continue
        describe = DESCRIPTION.get(tag, 'DescriptionOf'+tag)
        # Segment stock amounts sit in an instant context while their names sit in the matching duration context.
        label = words.get((describe, ctx)) or words.get((describe, re.sub('I$', 'D', ctx)))
        column = ytd if tag in STOCK else column_of(ctx)
        if column not in columns: raise FilingError(f'{tag}: unknown period for {ctx}')
        digits = re.search(r'(\d*)[DI]?$', ctx).group(1)
        place = int((digits[1:] if ctx.startswith('D_') else digits) or 0)
        line = own.setdefault(tag, {}).setdefault((place, ' '.join((label or 'Unnamed line').split())), {})
        if line.setdefault(column, value) != value: raise FilingError(f'{tag}: two values for {ctx}')

    # Cash flow statements cover the year to date. FY2021 files tag them to the quarter column, so prove the column first.
    cash = next((c for c in ('FourD', 'OneD') if (ANCHOR['cash'], c) in amount), None)
    if cash and cash != ytd and columns[cash] != columns[ytd]:
        parts = [amount.get(k) for k in (('ProfitBeforeTax', ytd), ('AdjustmentsForReconcileProfitLoss', cash), ('CashFlowsFromUsedInOperations', cash))]
        if all(parts) and abs(Decimal(parts[0])+Decimal(parts[1])-Decimal(parts[2])) <= 20000:
            issues.append('The cash flow statement is tagged to the quarter, but it starts from the year-to-date profit. It is stored as year to date.')
        else:
            issues.append('The cash flow statement is tagged to the quarter and does not tie to the year-to-date profit. It was left out.')
            cash = None

    present = {s for s, a in ANCHOR.items() if any((a, c) in amount for c in ('OneD', 'FourD', 'OneI'))}
    if not cash: present.discard('cash')
    present |= {s for s, _, _, tags, line in FORM if s in ('oci', 'segments') and any((t, c) in amount for t in tags or [] for c in ('OneD', 'FourD', 'OneI'))}
    tables, used = {}, set()
    for name in ('income', 'balance', 'cash', 'oci', 'segments'):
        if name not in present: continue
        single, rows = name in ('balance', 'cash'), []
        cols = [ytd] if single else names

        def add(label, path, values, heading=False):
            raw = [Decimal(v) if v else None for v in values]
            rows.append(dict(statement=name, seq=len(rows), label=label, path=list(path), heading=heading, text=values, raw=raw))

        for statement, path, label, tags, line in FORM:
            if statement != name: continue
            if not tags:
                add(label, path, [None]*len(cols), True)
                for (_, own_label), values in sorted(own.get(line, {}).items(), key=lambda x: x[0][0]):
                    add(own_label, (*path, label), [values.get(c) for c in cols])
                continue
            if CASH_BALANCE in tags:
                add(label, path, [balance_at(cash_balances, label == OPENING, cash)])
                continue
            values = []
            for c in cols:
                if name == 'balance' or tags[0] in STOCK: look = ['OneI', 'OneD', 'FourD'] if c == ytd else []
                else: look = [cash if name == 'cash' and tags[0] != 'ProfitBeforeTax' else c]
                found = {amount[(t, x)]: (t, x) for t in tags for x in look if (t, x) in amount}
                if len({Decimal(v) for v in found if v}) > 1: raise FilingError(f'{label}: conflicting values')
                values.append(next((v for v in found if v), None))
            add(label, path, values)
        # Drop sections that this version of the form does not contain.
        for i in range(len(rows)-1, -1, -1):
            r = rows[i]
            if r['heading'] and not (i+1 < len(rows) and len(rows[i+1]['path']) > len(r['path'])): del rows[i]
        for i, r in enumerate(rows): r['seq'] = i
        tables[name] = dict(rows=rows, periods=[columns[c] for c in cols])
    unknown = sorted({t for (t, c), v in amount.items() if t not in KNOWN and v and Decimal(v)})
    if unknown: issues.append('Tagged amounts with no line on the form were not imported: '+', '.join(unknown)+'.')
    money = [Decimal(v) for (t, c), v in amount.items() if v and not re.search('PerShare|Ratio|FaceValue', t)]
    step = 10**5 if all(v % 10**5 == 0 for v in money) else 10**4
    meta = dict(isin=info('ISIN'), symbol=info('Symbol'), company=info('NameOfTheCompany'),
        basis=info('NatureOfReportStandaloneConsolidated'), fy_start=info('DateOfStartOfFinancialYear'), period_end=str(end),
        reporting=info('ReportingQuarter'), audited=words.get(('WhetherResultsAreAuditedOrUnaudited', ytd)),
        approved=info('DateOfBoardMeetingWhenFinancialResultsWereApproved'))
    return dict(meta=meta, tables=tables, step=step, issues=issues)


def balance_at(found, opening, cash):
    """Opening and closing cash share one tag. Newer files date them. Older ones list opening first; the roll-forward check tests that."""
    dated = [v for c, v in found if c == ('PY_I' if opening else 'OneI')]
    if dated: return dated[0]
    plain = [v for c, v in found if c == cash]
    return plain[0 if opening else 1] if len(plain) == 2 else None
