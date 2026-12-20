"""Simple aerodynamic digital twin for a wind turbine."""

from __future__ import annotations

from math import pi


def calculate_wind_power(
    wind_speed_m_s: float,
    *,
    rotor_radius_m: float = 40.0,
    air_density_kg_m3: float = 1.225,
    power_coefficient: float = 0.42,
    drivetrain_efficiency: float = 0.94,
    rated_power_kw: float = 2000.0,
    cut_in_speed_m_s: float = 3.0,
    rated_speed_m_s: float = 12.0,
    cut_out_speed_m_s: float = 25.0,
) -> dict[str, float | str]:
    """Estimate turbine output and rated-power ratio from wind speed.

    Defaults describe a generic 2 MW turbine. Replace them with the turbine
    datasheet and measured power curve for production use.
    """
    if wind_speed_m_s < 0:
        raise ValueError("wind_speed_m_s must be non-negative")
    if rotor_radius_m <= 0 or air_density_kg_m3 <= 0 or rated_power_kw <= 0:
        raise ValueError("rotor radius, air density and rated power must be positive")
    if not 0 <= power_coefficient <= 0.593:
        raise ValueError("power_coefficient must be between 0 and the Betz limit (0.593)")
    if not 0 < drivetrain_efficiency <= 1:
        raise ValueError("drivetrain_efficiency must be in (0, 1]")
    if not 0 <= cut_in_speed_m_s < rated_speed_m_s < cut_out_speed_m_s:
        raise ValueError("speeds must satisfy 0 <= cut-in < rated < cut-out")

    swept_area_m2 = pi * rotor_radius_m**2
    available_power_kw = (
        0.5 * air_density_kg_m3 * swept_area_m2 * wind_speed_m_s**3 / 1000
    )

    if wind_speed_m_s < cut_in_speed_m_s:
        state = "below_cut_in"
        generated_power_kw = 0.0
    elif wind_speed_m_s >= cut_out_speed_m_s:
        state = "above_cut_out"
        generated_power_kw = 0.0
    else:
        state = "rated" if wind_speed_m_s >= rated_speed_m_s else "generating"
        generated_power_kw = min(
            available_power_kw * power_coefficient * drivetrain_efficiency,
            rated_power_kw,
        )

    return {
        "wind_speed_m_s": wind_speed_m_s,
        "available_wind_power_kw": round(available_power_kw, 3),
        "generated_power_kw": round(generated_power_kw, 3),
        "rated_power_ratio": round(generated_power_kw / rated_power_kw, 5),
        "operating_state": state,
    }