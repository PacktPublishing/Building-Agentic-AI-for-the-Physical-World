import math

DISPLACEMENT_CM3_PER_REV = 15.0
LEAKAGE_COEFFICIENT = 0.05


def calculate_water_viscosity(temperature_c: float) -> float:
    """Calculate the dynamic viscosity of water in mPa*s (or cP) by temperature.

    Uses the empirical Vogel equation.
    """
    if temperature_c < 0:
        temperature_c = 0  # Lower temperature limit for liquid water.

    # Empirical constants for water.
    a = 0.02939
    b = 507.88
    c = 149.3

    # Vogel equation: mu = A * exp(B / (T + C)), with T in kelvin.
    temperature_k = temperature_c + 273.15
    viscosity = a * math.exp(b / (temperature_k - c))
    return viscosity


def calculate_pump_output_flow(
    temperature_c: float,
    pressure_bar: float,
    rpm: float,
    displacement_cm3_per_rev: float = DISPLACEMENT_CM3_PER_REV,
    leakage_coefficient: float = LEAKAGE_COEFFICIENT,
) -> float:
    """Calculate the actual output flow of a positive-displacement pump.

    Args:
        temperature_c: Fluid temperature in degrees Celsius.
        pressure_bar: Pump discharge pressure in bar.
        rpm: Pump speed in revolutions per minute.
        displacement_cm3_per_rev: Pump displacement in cm^3 per revolution.
        leakage_coefficient: Empirical geometric leakage coefficient (K1).

    Returns:
        Actual output flow in liters per minute.
    """
    # Calculate theoretical flow without leakage.
    theoretical_flow = (displacement_cm3_per_rev * rpm) / 1000.0

    # Calculate dynamic viscosity based on temperature.
    viscosity = calculate_water_viscosity(temperature_c)

    # Internal leakage increases with pressure and decreases with viscosity.
    leakage = leakage_coefficient * (pressure_bar / viscosity)

    # Calculate actual output flow.
    actual_flow = theoretical_flow - leakage

    # Flow cannot be negative.
    return max(0.0, actual_flow)


if __name__ == "__main__":
    # Pump design parameters.
    displacement_cm3_per_rev = 15.0
    leakage_coefficient = 0.05

    # Operating conditions read from the sensors.
    current_rpm = 1450.0
    current_pressure_bar = 10.0

    # Simulate two temperatures to illustrate the effect of heat.
    flow_at_20c = calculate_pump_output_flow(
        temperature_c=20.0,
        pressure_bar=current_pressure_bar,
        rpm=current_rpm,
        displacement_cm3_per_rev=displacement_cm3_per_rev,
        leakage_coefficient=leakage_coefficient,
    )

    flow_at_65c = calculate_pump_output_flow(
        temperature_c=65.0,
        pressure_bar=current_pressure_bar,
        rpm=current_rpm,
        displacement_cm3_per_rev=displacement_cm3_per_rev,
        leakage_coefficient=leakage_coefficient,
    )

    print(
        f"--- Positive-displacement pump simulation "
        f"({displacement_cm3_per_rev} cm^3/rev at {current_rpm} RPM, "
        f"{current_pressure_bar} bar) ---"
    )
    print(
        f"Maximum theoretical flow: "
        f"{(displacement_cm3_per_rev * current_rpm) / 1000.0:.2f} L/min"
    )
    print(f"Actual flow at 20°C: {flow_at_20c:.2f} L/min")
    print(
        f"Actual flow at 65°C: {flow_at_65c:.2f} L/min "
        "(lower efficiency due to reduced fluid viscosity)"
    )
