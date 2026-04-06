import CoolProp.CoolProp as CP
import numpy as np
import matplotlib.pyplot as plt
import streamlit as st


def MVR(m_vapor, T_vapor, P_vapor, stages=2, final_pressure=3.5, attemporation_temp=70, condensate_temp=90, last_stage_superheat=10, isentropic_efficiency=0.8, mech_efficiency=0.95, default_superheat=20):
    initial_pressure = P_vapor * 1e5
    final_pressure *= 1e5
    current_temperature = T_vapor + 273.15 + 3  # Add 3°C superheat
    current_mass_flow = m_vapor
    total_power = 0
    stage_temps = []
    
    h1 = CP.PropsSI('H', 'T', current_temperature, 'P', initial_pressure, 'Water')
    
    for stage in range(stages):
        pressure_ratio = (final_pressure / initial_pressure) ** (1 / stages)
        next_pressure = initial_pressure * pressure_ratio
        
        s1 = CP.PropsSI('S', 'T', current_temperature, 'P', initial_pressure, 'Water')
        h2s = CP.PropsSI('H', 'S', s1, 'P', next_pressure, 'Water')
        h2a = h1 + (h2s - h1) / isentropic_efficiency
        
        power = current_mass_flow * (h2a - h1)
        total_power += power
        
        initial_pressure = next_pressure
        current_temperature = CP.PropsSI('T', 'H', h2a, 'P', initial_pressure, 'Water')
        stage_temps.append(current_temperature - 273.15)
        
        Tsat = CP.PropsSI('T', 'Q', 0, 'P', initial_pressure, 'Water')
        target_temp = Tsat + (default_superheat if stage < stages - 1 else last_stage_superheat)
        
        if current_temperature > target_temp:
            h_water = CP.PropsSI('H', 'T', attemporation_temp + 273.15, 'P', initial_pressure, 'Water')
            h_steam = CP.PropsSI('H', 'T', target_temp, 'P', initial_pressure, 'Water')
            Q_excess = current_mass_flow * (CP.PropsSI('H', 'T', current_temperature, 'P', initial_pressure, 'Water') - h_steam)
            water_needed = Q_excess / (h_steam - h_water)
            current_mass_flow += water_needed
            current_temperature = target_temp
        
        h1 = CP.PropsSI('H', 'T', current_temperature, 'P', initial_pressure, 'Water')

    h_out = CP.PropsSI('H', 'T', current_temperature, 'P', initial_pressure, 'Water')
    h_in = CP.PropsSI('H', 'T', T_vapor + 273.15, 'P', P_vapor * 1e5, 'Water')
    h_condensate = CP.PropsSI('H', 'T', condensate_temp + 273.15, 'P', initial_pressure, 'Water')
    
    energy_added = current_mass_flow * h_out - m_vapor * h_in - (current_mass_flow-m_vapor)*h_condensate
    cop_1 = energy_added / (total_power / mech_efficiency)
    cop_2 = (current_mass_flow * (h_out - h_condensate)) / (total_power / mech_efficiency)
    
    total_power_mw = total_power / 1e6
    output_enthalpy_mw = current_mass_flow * h_out / 1e6
    input_enthalpy_mw = m_vapor * h_in / 1e6
    condensate_enthalpy_mw = current_mass_flow * h_condensate / 1e6
    
    return total_power_mw/mech_efficiency, current_mass_flow, cop_1, cop_2, stage_temps, output_enthalpy_mw, input_enthalpy_mw, condensate_enthalpy_mw

def MVR_main(stages, initial_pressure, initial_temperature, initial_mass_flow, final_pressure, attemporation_temp, condensate_temp, last_stage_superheat, isentropic_efficiency, mech_efficiency, default_superheat):
    initial_pressure *= 1e5 
    final_pressure *= 1e5
    
    current_pressure = initial_pressure
    current_temperature = initial_temperature + 273.15  # Convert to Kelvin
    current_mass_flow = initial_mass_flow
    total_power = 0
    stage_temps = []
    stages = int(stages)
    
    superheat_temps = [default_superheat] * (stages - 1) + [last_stage_superheat]
    
    h1 = CP.PropsSI('H', 'T', current_temperature, 'P', current_pressure, 'Water')
    
    stage_data = []

    for stage in range(stages):
        pressure_ratio = (final_pressure / initial_pressure) ** (1 / stages)
        next_pressure = current_pressure * pressure_ratio
        
        s1 = CP.PropsSI('S', 'T', current_temperature, 'P', current_pressure, 'Water')
        h2s = CP.PropsSI('H', 'S', s1, 'P', next_pressure, 'Water')
        h2a = h1 + (h2s - h1) / isentropic_efficiency
        
        power = current_mass_flow * (h2a - h1)
        total_power += power
        
        current_pressure = next_pressure
        current_temperature = CP.PropsSI('T', 'H', h2a, 'P', current_pressure, 'Water')
        
        stage_temps.append(round(current_temperature - 273.15, 1))  # Convert to Celsius
        
        Tsat = CP.PropsSI('T', 'Q', 0, 'P', current_pressure, 'Water')
        target_temp = Tsat + superheat_temps[stage]
        
        if current_temperature > target_temp:
            h_water = CP.PropsSI('H', 'T', attemporation_temp + 273.15, 'P', current_pressure, 'Water')
            h_steam = CP.PropsSI('H', 'T', target_temp, 'P', current_pressure, 'Water')
            Q_excess = current_mass_flow * (CP.PropsSI('H', 'T', current_temperature, 'P', current_pressure, 'Water') - h_steam)
            water_needed = Q_excess / (h_steam - h_water)
            current_mass_flow += water_needed
            current_temperature = target_temp
        
        stage_temps.append(round(current_temperature - 273.15, 1))  # Convert to Celsius
        h1 = CP.PropsSI('H', 'T', current_temperature, 'P', current_pressure, 'Water')
        
        stage_data.append({
            'stage': stage + 1,
            'pressure': current_pressure / 1e5,
            'enthalpy': h1,
            'temperature': current_temperature - 273.15,  # Convert to Celsius
            'power': power,
            'entropy': CP.PropsSI('S', 'T', current_temperature, 'P', current_pressure, 'Water')
        })

    h_out = CP.PropsSI('H', 'T', current_temperature, 'P', current_pressure, 'Water')
    h_in = CP.PropsSI('H', 'T', initial_temperature + 273.15, 'P', initial_pressure, 'Water')
    h_condensate = CP.PropsSI('H', 'T', condensate_temp + 273.15, 'P', current_pressure, 'Water')
    
    energy_added = current_mass_flow * h_out - initial_mass_flow * h_in - (current_mass_flow-initial_mass_flow)*h_condensate
    cop_1 = energy_added / (total_power / mech_efficiency)
    cop_2 = (current_mass_flow * (h_out - h_condensate)) / (total_power / mech_efficiency)
    
    total_power_mw = total_power / 1e6  # Convert to MW
    output_enthalpy_mw = current_mass_flow * h_out / 1e6  # Convert to MW
    input_enthalpy_mw = initial_mass_flow * h_in / 1e6  # Convert to MW
    condensate_enthalpy_mw = current_mass_flow * h_condensate / 1e6  # Convert to MW

    # Return a dictionary
    return {
        'total_power_mw': total_power_mw / mech_efficiency,
        'current_mass_flow': current_mass_flow,
        'cop_MVR_1': cop_1,
        'cop_MVR_only': cop_2,
        'stage_temps': stage_temps,
        'output_enthalpy_mw': output_enthalpy_mw,
        'input_enthalpy_mw': input_enthalpy_mw,
        'condensate_enthalpy_mw': condensate_enthalpy_mw,
        #'stage_data': stage_data
    }
def flash_calculation(m_in, T_in, P_in, P_out):
    """Perform flash drum calculation using CoolProp."""
    h_in = CP.PropsSI('H', 'T', T_in, 'P', P_in, 'Water')
    h_L = CP.PropsSI('H', 'P', P_out, 'Q', 0, 'Water')
    h_V = CP.PropsSI('H', 'P', P_out, 'Q', 1, 'Water')
    
    x = max(0, min(1, (h_in - h_L) / (h_V - h_L)))
    
    m_vapor = m_in * x
    m_liquid = m_in - m_vapor
    
    T_out = CP.PropsSI('T', 'P', P_out, 'Q', 0, 'Water') - 273.15  # °C
    Q_vap = m_vapor * h_V / 1e6
    
    return m_vapor, m_liquid, T_out, P_out / 1e5, Q_vap  # Return bar for pressure

def check_flashing_pressure(T_liquid, temp_diff):
    if T_liquid < 60:
        return None, None  # T_liquid must be at least 60°C

    # Calculate the saturation temperature limit
    sat_temp_limit = T_liquid - temp_diff  # subtract 5°C from the liquid temperature

    # Convert temperature to Kelvin for CoolProp
    sat_temp_limit_K = sat_temp_limit + 273.15

    # Get the saturation pressure at this temperature in Pa
    P_flash_pa = CP.PropsSI('P', 'T', sat_temp_limit_K, 'Q', 0, 'Water')
    
    # Convert the pressure from Pa to bar
    P_flash_bar = P_flash_pa / 1e5
    
    return P_flash_bar, sat_temp_limit

'-------------------------------------------------------------------------------------'

def MVR_heat_recovery_func(m_hot, T_in_hot, P_in_hot, pinch, P_in_cold, fluid_hot='Water', fluid_cold='Water'):
    """
    Perform a heat exchanger calculation with given hot side and cold side parameters using CoolProp.
    
    Parameters:
    - m_hot: Mass flow rate of the hot stream (kg/s)
    - T_in_hot: Inlet temperature of the hot stream (K)
    - P_in_hot: Inlet pressure of the hot stream (Pa)
    - pinch: Temperature pinch point for the hot stream (K)
    - P_in_cold: Inlet pressure of the cold stream (Pa)
    - fluid_hot: The hot stream working fluid (default is 'Water')
    - fluid_cold: The cold stream working fluid (default is 'Water')
    
    Returns:
    - Q: Heat transferred in the heat exchanger (MW)
    - T_out_hot: Outlet temperature of the hot stream (Celsius)
    - m_cold: Mass flow rate of the cold stream (kg/s)
    - T_in_cold: Inlet temperature of the cold stream (Celsius)
    - T_out_cold: Outlet temperature of the cold stream (Celsius)
    - P_out_hot: Outlet pressure of the hot stream (Bar)
    - P_out_cold: Outlet pressure of the cold stream (Bar)
    """

    # Hot side calculations
    
    T_out_hot = T_in_hot - pinch  # C
    h_in_hot = CP.PropsSI('H', 'T', T_in_hot+273.15, 'P', P_in_hot*1e5, fluid_hot)
    h_out_hot = CP.PropsSI('H', 'T', T_out_hot+273.15, 'P', P_in_hot*1e5, fluid_hot)
    
    # Heat transferred by the hot stream
    Q = m_hot * (h_in_hot - h_out_hot) / 1e6  # MW
    
    # Cold side calculations
    h_out_cold = CP.PropsSI('H', 'P', P_in_cold*1e5, 'Q', 1, fluid_cold)  # Enthalpy at vapor state
    T_out_cold = CP.PropsSI('T', 'P', P_in_cold*1e5, 'Q', 1, fluid_cold)  
    T_in_cold = T_out_cold - 5  # °C
    
    # Calculate enthalpy at cold side inlet
    h_in_cold = CP.PropsSI('H', 'T', T_in_cold, 'P', P_in_cold*1e5, fluid_cold)  
    
    # Mass flow rate of the cold stream
    m_cold = Q * 1e6 / (h_out_cold - h_in_cold)  # kg/s
    
    # Assuming no pressure drop in the heat exchanger
    P_out_hot = P_in_hot  # Convert to Bar
    P_out_cold = P_in_cold   # Convert to Bar
    
    return Q, T_out_hot, m_cold, T_in_cold-273.15, T_out_cold-273.15, P_out_hot, P_out_cold

'--------------------------------------------------------------------------------------'

def plot_feasibility_graph(initial_pressure, initial_mass_flow):
    # Prepare data for plotting
    pressure = np.array([0.5, 1.5, 2.5, 3.5, 4.5, 5.5])  # Pressure in bar
    flow_rate = np.array([20, 45, 70, 95, 120, 150])  # Flow rate in tons per hour

    plt.figure()
    plt.plot(pressure, flow_rate, color='black')  # Plot the line
    plt.fill_between(pressure, flow_rate, 0, where=(pressure >= 0.5), color='red', alpha=0.3)
    plt.fill_between(pressure, flow_rate, max(flow_rate), color='green', alpha=0.3)
    plt.fill_betweenx([0, max(flow_rate)], 0, 0.5, color='yellow', alpha=0.3)
    plt.xlabel('Pressure (bar)')
    plt.ylabel('Flow rate (tons/hour)')
    plt.xlim(0, 6)
    plt.ylim(0, 160)
    plt.axvline(x=0.5, color='black', linewidth=2)
    plt.grid(True)

    plt.text(2, 100, 'Good SE fit', fontsize=12, va='center', ha='center', backgroundcolor='white')
    plt.text(4, 20, 'No SE product fit', fontsize=12, va='center', ha='center', backgroundcolor='white')

    # Plot the feasibility point
    plt.plot(initial_pressure, initial_mass_flow, 'ko', markersize=10)  # Add the new point

    st.pyplot(plt)

