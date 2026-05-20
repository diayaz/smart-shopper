"""
shipper.py - Shipping intermediary models.
Defines BaseShipper and region-specific subclasses.
"""


class BaseShipper:
    """
    Base class for all shipping intermediaries.
    Encapsulates name, rate per kg, and base fixed fee.
    """

    def __init__(self, name: str, rate_per_kg: float, fixed_fee: float,
                 delivery_days: int, origin_country: str):
        """
        Args:
            name: Shipper name (e.g. 'Shipito').
            rate_per_kg: Cost per kilogram in USD.
            fixed_fee: Fixed handling fee in USD.
            delivery_days: Estimated days to Kazakhstan.
            origin_country: Country this shipper operates from.
        """
        self._name = name
        self._rate_per_kg = rate_per_kg
        self._fixed_fee = fixed_fee
        self._delivery_days = delivery_days
        self._origin_country = origin_country

    @property
    def name(self) -> str:
        return self._name

    @property
    def delivery_days(self) -> int:
        return self._delivery_days

    @property
    def origin_country(self) -> str:
        return self._origin_country

    def calculate_shipping(self, weight_kg: float) -> float:
        """
        Calculate shipping cost for a given weight.

        Args:
            weight_kg: Weight of the package.

        Returns:
            Total shipping cost in USD.
        """
        return round(self._fixed_fee + (self._rate_per_kg * weight_kg), 2)

    def summary(self) -> dict:
        return {
            "name": self._name,
            "origin": self._origin_country,
            "rate_per_kg": self._rate_per_kg,
            "fixed_fee": self._fixed_fee,
            "delivery_days": self._delivery_days,
            "type": self.__class__.__name__,
        }

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name={self._name!r}, rate=${self._rate_per_kg}/kg)"


class USAShipper(BaseShipper):
    """Shipping intermediary based in the USA (e.g. Shipito, MyUS, Qwintry)."""

    # Pre-configured USA shippers
    SHIPPERS = {
        "Shipito":  {"rate_per_kg": 14.0, "fixed_fee": 3.0,  "delivery_days": 14},
        "MyUS":     {"rate_per_kg": 15.5, "fixed_fee": 5.0,  "delivery_days": 12},
        "Qwintry":  {"rate_per_kg": 13.0, "fixed_fee": 4.0,  "delivery_days": 16},
    }

    def __init__(self, name: str):
        if name not in self.SHIPPERS:
            raise ValueError(f"Unknown USA shipper: {name}. Choose from {list(self.SHIPPERS)}")
        cfg = self.SHIPPERS[name]
        super().__init__(name, cfg["rate_per_kg"], cfg["fixed_fee"],
                         cfg["delivery_days"], "USA")

    def calculate_shipping(self, weight_kg: float) -> float:
        """USA shippers apply a minimum weight of 0.5 kg."""
        effective_weight = max(weight_kg, 0.5)
        return super().calculate_shipping(effective_weight)


class ChinaShipper(BaseShipper):
    """Shipping intermediary from China (e.g. Boxberry China, СДЭК)."""

    SHIPPERS = {
        "Boxberry China": {"rate_per_kg": 8.0,  "fixed_fee": 2.0,  "delivery_days": 25},
        "CDEK China":     {"rate_per_kg": 9.5,  "fixed_fee": 3.0,  "delivery_days": 20},
        "AliExpress Std": {"rate_per_kg": 5.0,  "fixed_fee": 0.0,  "delivery_days": 30},
    }

    def __init__(self, name: str):
        if name not in self.SHIPPERS:
            raise ValueError(f"Unknown China shipper: {name}. Choose from {list(self.SHIPPERS)}")
        cfg = self.SHIPPERS[name]
        super().__init__(name, cfg["rate_per_kg"], cfg["fixed_fee"],
                         cfg["delivery_days"], "China")


class EuropeShipper(BaseShipper):
    """Shipping intermediary from Europe."""

    SHIPPERS = {
        "Boxberry EU":  {"rate_per_kg": 12.0, "fixed_fee": 4.0,  "delivery_days": 18},
        "CDEK Europe":  {"rate_per_kg": 13.5, "fixed_fee": 5.0,  "delivery_days": 15},
    }

    def __init__(self, name: str):
        if name not in self.SHIPPERS:
            raise ValueError(f"Unknown Europe shipper: {name}. Choose from {list(self.SHIPPERS)}")
        cfg = self.SHIPPERS[name]
        super().__init__(name, cfg["rate_per_kg"], cfg["fixed_fee"],
                         cfg["delivery_days"], "Europe")


def get_all_shippers() -> list:
    """Generator: yield all available shipper instances."""
    for name in USAShipper.SHIPPERS:
        yield USAShipper(name)
    for name in ChinaShipper.SHIPPERS:
        yield ChinaShipper(name)
    for name in EuropeShipper.SHIPPERS:
        yield EuropeShipper(name)
