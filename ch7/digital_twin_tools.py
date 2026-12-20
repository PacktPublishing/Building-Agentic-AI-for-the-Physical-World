"""LangGraph tool for querying a digital twin model."""

from __future__ import annotations
import onnxruntime as rt
import numpy as np

from langchain_core.tools import tool

V_CUT_IN = 3.0  # m/s
V_CUT_OUT = 25.0  # m/s
ROTOR_RADIUS = 40.0  # m; generic 2 MW demonstration assumption
AIR_DENSITY = 1.225  # kg/m^3
POWER_COEFFICIENT = 0.42
EFFICIENCY = 0.94
P_RATED = 2000.0  # kW; generic 2 MW demonstration assumption


def estimate_wind_power(
    wind_speed: float | np.ndarray,
    *,
    rotor_radius: float = ROTOR_RADIUS,
    air_density: float = AIR_DENSITY,
    power_coefficient: float = POWER_COEFFICIENT,
    efficiency: float = EFFICIENCY,
    rated_power: float = P_RATED,
    cut_in_speed: float = V_CUT_IN,
    cut_out_speed: float = V_CUT_OUT,
) -> dict[str, float | np.ndarray]:
    """Estimate wind power and rated-power ratio using the aerodynamic power formula.

    The generic 2 MW defaults are demonstration assumptions. Replace them with
    the turbine datasheet or a measured power curve for operational use.

    Args:
        wind_speed: Wind speed in m/s, as a scalar or NumPy array.
        rotor_radius: Rotor radius in m.
        air_density: Air density in kg/m^3.
        power_coefficient: Turbine power coefficient, at most the Betz limit.
        efficiency: Drivetrain efficiency between 0 and 1.
        rated_power: Turbine rated power in kW.
        cut_in_speed: Minimum wind speed at which the turbine generates power, in m/s.
        cut_out_speed: Wind speed at which the turbine shuts down, in m/s.

    Returns:
        Generated power in kW and its ratio to rated power. Scalar input produces
        scalar results; array input produces arrays with the same shape.
    """
    wind_speed = np.asarray(np.atleast_1d(wind_speed), dtype=float)

    swept_area = np.pi * rotor_radius**2
    available_power_kw = (
        0.5 * air_density * swept_area * wind_speed**3
        * power_coefficient * efficiency / 1000
    )
    operating = (wind_speed >= cut_in_speed) & (wind_speed < cut_out_speed)
    generated_power_kw = np.where(
        operating,
        np.minimum(available_power_kw, rated_power),
        0.0,
    )
    rated_power_ratio = generated_power_kw / rated_power

    if wind_speed.size == 1:
        return {
            "generated_power_kw": float(generated_power_kw.item()),
            "rated_power_ratio": float(rated_power_ratio.item()),
        }
    return {
        "generated_power_kw": generated_power_kw,
        "rated_power_ratio": rated_power_ratio,
    }

def estimate_pump_output_flow(
    temperature_c: float,
    pressure_bar: float,
    rpm: float
) -> float:
    """Estimate the actual output flow of a positive-displacement pump.

    Args:
        temperature_c: Fluid temperature in degrees Celsius.
        pressure_bar: Pump discharge pressure in bar.
        rpm: Pump speed in revolutions per minute.

    Returns:
        Actual output flow in liters per minute.
    """

    print("estimate_pump_output_flow", temperature_c, pressure_bar, rpm)
    sess = rt.InferenceSession("data/pump_model.onnx", providers=["CPUExecutionProvider"])

    input_name = sess.get_inputs()[0].name
    output_names = [output.name for output in sess.get_outputs()]

    pred_onx = sess.run(output_names, {input_name: np.array([[pressure_bar, rpm, temperature_c]], dtype=np.float32)})
    print("pred_onx", pred_onx)
    return np.max(pred_onx)  # Assuming the output is a single value

def dt_wind_turbine(asset_context: dict[str, str],
                   values: dict[str, float]) -> dict[str, float]:
    """Estimate wind turbine power output and rated-power ratio."""

    return {"values": [{"expected_wind_power":estimate_wind_power(values["wind_speed"])}], "answer": "no anomalous"}


def dt_pump(
    asset_context: dict[str, str],
    values: dict[str, float],
) -> dict[str, list[dict[str, float]]]:
    """Estimate pump output flow from pressure, speed and temperature."""

    print("dt_pump", asset_context, values)
    expected_flow_rate = estimate_pump_output_flow(
        temperature_c=values["temperature"],
        pressure_bar=values["pressure"],
        rpm=values["rpm"],
    )
    return {"values": [{"expected_flow_rate": expected_flow_rate}], "answer": "no anomalous"}


@tool
def digital_twin(
    url: str,
    asset_context: dict[str, str] | None = None,
    values: dict[str, float] | None = None,
) -> dict[str, str | dict[str, float] | None]:
    """Call the digital twin model at the given URL with measurement values.

    Args:
        url: URL of the digital twin model endpoint.
        asset_context: Contextual information about the asset, for example {"location": "North Sea"}.
        values: Mapping of measurement or tag names to their numeric values,
            for example {"pressure": 1.0}.
    """

    if url == "http://twin-runtime:8080/wind_turbine_1":
        return dt_wind_turbine(asset_context, values)
    elif url == "http://twin-runtime:8080/pump_1":
        return dt_pump(asset_context, values)
    else:
        return {"values": values, "answer": "no anomalous"}
