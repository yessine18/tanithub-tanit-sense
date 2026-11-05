from tanit_sense.ingestion.decensoring import StockoutDecensor


def test_in_stock_days_preserve_original_sales():
    sales = [10.0, 15.0, 12.0]
    inventory = [50, 40, 30]
    decensored = StockoutDecensor.decensor_demand_series(sales, inventory)
    assert decensored == [10.0, 15.0, 12.0]


def test_stockout_day_is_imputed_with_recent_run_rate():
    # 5 days of normal sales averaging 10.0, followed by a stockout day where sales=0 and stock=0
    sales = [10.0, 10.0, 10.0, 10.0, 10.0, 0.0]
    inventory = [20, 15, 10, 5, 1, 0]
    decensored = StockoutDecensor.decensor_demand_series(sales, inventory)

    assert decensored[0:5] == [10.0, 10.0, 10.0, 10.0, 10.0]
    # The stockout day (day 5) must be imputed to approximately 10.0 rather than remaining 0.0
    assert decensored[5] == 10.0


def test_closed_days_are_not_flagged_as_stockouts():
    # If store was closed on day 2, sales are 0 but inventory is 20 -> no imputation
    sales = [10.0, 0.0, 10.0]
    inventory = [20, 20, 10]
    open_flags = [True, False, True]
    decensored = StockoutDecensor.decensor_demand_series(sales, inventory, open_flags)
    assert decensored == [10.0, 0.0, 10.0]
