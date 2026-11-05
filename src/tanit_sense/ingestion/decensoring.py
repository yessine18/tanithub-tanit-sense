import numpy as np


class StockoutDecensor:
    """Imputes latent unfulfilled demand during stockout periods (I_on_hand == 0).

    Prevents downward forecast bias caused by treating stockouts as zero customer demand.
    """

    MAX_STOCKOUT_WINDOW_DAYS: int = 30

    @classmethod
    def decensor_demand_series(
        cls,
        observed_sales: list[float],
        on_hand_inventory: list[int],
        store_open_flags: list[bool] | None = None,
    ) -> list[float]:
        """Replaces zero sales on confirmed stockout days with imputed latent demand."""
        n = len(observed_sales)
        if n != len(on_hand_inventory):
            raise ValueError("Sales and inventory series must have identical length")

        if store_open_flags is None:
            store_open_flags = [True] * n

        sales_arr = np.array(observed_sales, dtype=float)
        inv_arr = np.array(on_hand_inventory, dtype=int)
        open_arr = np.array(store_open_flags, dtype=bool)

        decensored = np.copy(sales_arr)

        # Iterate through timeline
        for t in range(n):
            if open_arr[t] and inv_arr[t] == 0:
                # Stockout condition detected on open operating day
                # Calculate mean sales rate over the preceding 14 valid in-stock days
                lookback_start = max(0, t - 14)
                preceding_sales = [
                    sales_arr[i] for i in range(lookback_start, t) if open_arr[i] and inv_arr[i] > 0
                ]

                if preceding_sales:
                    lambda_rate = float(np.mean(preceding_sales))
                    # Deterministic expected Poisson value for reproducibility
                    decensored[t] = max(1.0, round(lambda_rate, 2))
                else:
                    # Fallback to current observation if no prior history
                    decensored[t] = sales_arr[t]

        return [float(x) for x in decensored.tolist()]
