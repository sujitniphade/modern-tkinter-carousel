"""
hex_parser.py - Hex data parser
"""

import time
from typing import Dict, Optional
from ..core.models import GraphData



# =====================
# HEX DATA PARSER
# =====================
class HexDataParser:
    """Hex data parser for large data responses"""
    
    def __init__(self, system_settings):
        self.system_settings = system_settings
        self.gain_factor = 10
        self.lc_cal_value = system_settings.lc_cal_value
        self.expected_graphs = 97
        self.bytes_per_graph = 4
        self.hex_chars_per_graph = 8
        self.min_hex_chars = self.expected_graphs * self.hex_chars_per_graph
    
        
    def set_gain_factor(self, gain: int):
        """Set gain factor"""
        self.gain_factor = gain
        print(f"✅ Gain factor updated to: {gain}")
    
    def hex_to_decimal(self, hex_value: str) -> Optional[int]:
        """Convert hex string to decimal"""
        try:
            return int(hex_value, 16)
        except (ValueError, TypeError):
            return None
    
    def calculate_voltage(self, decimal_value: int) -> float:
        if decimal_value is None:
            return 0.0
        return (6000 / 1023) * decimal_value / 10
    
    def calculate_temperature(self, decimal_value: int) -> float:
        if decimal_value is None:
            return 0.0
        return (2500 / 1023) * decimal_value / 10
    
    def calculate_lc(self, decimal_value: int) -> float:
        """Calculate LC with current gain_factor"""
        if decimal_value is None:
            return 0.0        
        result = decimal_value * 2.44 / 10 * self.lc_cal_value 
        return result
    
    def validate_hex_response(self, hex_string: str) -> bool:
        """Validate hex response"""
        try:
            hex_clean = hex_string.replace(' ', '').strip()
            char_count = len(hex_clean)
            
            if char_count < self.min_hex_chars:
                return False
            
            return True
            
        except Exception as e:
            print(f"❌ Hex validation error: {e}")
            return False
    
    def parse_hex_response(self, hex_string: str) -> Dict[str, Dict[str, any]]:
        """Parse hex response - handle variable length responses"""
        try:
            hex_clean = hex_string.replace(' ', '').strip()
            
            if len(hex_clean) % 8 != 0:
                hex_clean = hex_clean[:-(len(hex_clean) % 8)]
            
            bytes_list = [hex_clean[i:i+2] for i in range(0, len(hex_clean), 2)]
            
            total_bytes = len(bytes_list)
            available_graphs = total_bytes // 4
            
            graphs_to_parse = min(available_graphs, self.expected_graphs)
            
            graphs_dict = {}
            start_index = 0
            
            for graph_num in range(1, graphs_to_parse + 1):
                graph_key = f"graph{graph_num}"
                graphs_dict[graph_key] = {}
                graph_data = graphs_dict[graph_key]

                if start_index + 3 >= len(bytes_list):
                    break
                
                lo1 = bytes_list[start_index]
                hi1 = bytes_list[start_index + 1]
                lo2 = bytes_list[start_index + 2]
                hi2 = bytes_list[start_index + 3]
                
                start_index += 4
                
                combined_hex1 = f"{hi1}{lo1}"
                combined_hex2 = f"{hi2}{lo2}"
                
                decimal_val1 = self.hex_to_decimal(combined_hex1)
                decimal_val2 = self.hex_to_decimal(combined_hex2)

                graph_data["position1_hex"] = combined_hex1
                graph_data["position2_hex"] = combined_hex2
                graph_data["position1_decimal"] = decimal_val1
                graph_data["position2_decimal"] = decimal_val2

                if graph_num == 1:
                    if decimal_val1 is not None:
                        graph_data["voltage_v"] = self.calculate_voltage(decimal_val1)
                    if decimal_val2 is not None:
                        graph_data["temperature_c"] = self.calculate_temperature(decimal_val2)
                else:
                    if decimal_val1 is not None:
                        graph_data["lc_value"] = self.calculate_lc(decimal_val1)
                        graph_data["lc_raw_decimal"] = decimal_val1
                    if decimal_val2 is not None:
                        graph_data["spark_value"] = decimal_val2
                        graph_data["spark_hex"] = combined_hex2
            
            return graphs_dict
            
        except Exception as e:
            print(f"❌ Hex parsing error: {e}")
            return {}
    
    def format_data_for_display(self, parsed_data: Dict[str, Dict[str, any]], 
                                is_real_data: bool = True) -> Dict[str, GraphData]:
        """Format parsed data for display"""
        try:
            if len(parsed_data) < self.expected_graphs:
                print(f"⚠️ Only {len(parsed_data)} graphs, display may be incomplete")
            
            formatted_data = {}
            current_time = time.time()
            
            graph1_data = parsed_data.get("graph1", {})
            shared_voltage = graph1_data.get("voltage_v")
            shared_temp = graph1_data.get("temperature_c")
            
            for k, graph_data in parsed_data.items():
                if not k.startswith("graph"):
                    continue
                    
                try:
                    gnum = int(k.replace("graph", ""))
                    gname = f"Graph{gnum}"
                    
                    if gnum == 1:
                        formatted_data[gname] = GraphData(
                            graph_name=gname,
                            graph_number=gnum,
                            voltage=shared_voltage,
                            temperature=shared_temp,
                            lc_value=None,
                            spark_value=None,
                            lc_raw_hex=None,
                            spark_raw_hex=None,
                            timestamp=current_time,
                            is_real_data=is_real_data
                        )
                    else:
                        formatted_data[gname] = GraphData(
                            graph_name=gname,
                            graph_number=gnum,
                            voltage=shared_voltage,
                            temperature=shared_temp,
                            lc_value=graph_data.get("lc_value"),
                            spark_value=graph_data.get("spark_value"),
                            lc_raw_hex=graph_data.get("position1_hex"),
                            spark_raw_hex=graph_data.get("position2_hex"),
                            timestamp=current_time,
                            is_real_data=is_real_data
                        )
                except Exception as e:
                    print(f"⚠️ Error formatting {k}: {e}")
                    continue
            
            if len(formatted_data) >= self.expected_graphs:
                formatted_data = self.shift_graph_values(formatted_data)
            else:
                print(f"⚠️ Skipping shift - only {len(formatted_data)} graphs")
            
            return formatted_data
            
        except Exception as e:
            print(f"❌ Data formatting error: {e}")
            return {}
    
    def shift_graph_values(self, formatted_data: Dict[str, 'GraphData']) -> Dict[str, 'GraphData']:
        """Shift LC and Spark values forward"""
        try:
            if not formatted_data or len(formatted_data) < self.expected_graphs:
                return formatted_data
            
            graph1_data = formatted_data.get('Graph1')
            if not graph1_data:
                return formatted_data
            
            shared_voltage = graph1_data.voltage
            shared_temp = graph1_data.temperature
            shared_timestamp = graph1_data.timestamp
            is_real = graph1_data.is_real_data
            
            shifted_data = {}
            
            for i in range(1, 97):
                current_graph = f"Graph{i}"
                next_graph = f"Graph{i+1}"
                
                if next_graph in formatted_data:
                    next_data = formatted_data[next_graph]
                    
                    shifted_data[current_graph] = GraphData(
                        graph_name=current_graph,
                        graph_number=i,
                        voltage=shared_voltage,
                        temperature=shared_temp,
                        lc_value=next_data.lc_value,
                        spark_value=next_data.spark_value,
                        lc_raw_hex=next_data.lc_raw_hex,
                        spark_raw_hex=next_data.spark_raw_hex,
                        timestamp=shared_timestamp,
                        is_real_data=is_real
                    )
                else:
                    if current_graph in formatted_data:
                        shifted_data[current_graph] = formatted_data[current_graph]
            
            if 'Graph97' in formatted_data:
                graph97_data = formatted_data['Graph97']
                shifted_data['Graph97'] = GraphData(
                    graph_name='Graph97',
                    graph_number=97,
                    voltage=shared_voltage,
                    temperature=shared_temp,
                    lc_value=graph97_data.lc_value,
                    spark_value=graph97_data.spark_value,
                    lc_raw_hex=graph97_data.lc_raw_hex,
                    spark_raw_hex=graph97_data.spark_raw_hex,
                    timestamp=shared_timestamp,
                    is_real_data=is_real
                )
            
            return shifted_data
            
        except Exception as e:
            print(f"❌ Shift graph values error: {e}")
            return formatted_data
    
    def format_hex_response(self, response_bytes: bytes) -> str:
        """Format bytes to hex string"""
        return ' '.join(f'{b:02X}' for b in response_bytes)
