"""
priority_manager.py - Dynamic tab priority based on visibility
"""

import threading

class TabPriorityManager:
    """Dynamic tab priority based on visibility"""
    
    def __init__(self):
        self.active_tab = None
        self.tab_panels = {}
        self.lock = threading.Lock()
        
        self.HIGH_PRIORITY = {
            'iteration_delay': 0.3,
            'gui_update': True,
            'graph_draw': True,
            'callback_interval': 0.5,
        }
        
        self.LOW_PRIORITY = {
            'iteration_delay': 1.0,
            'gui_update': False,
            'graph_draw': False,
            'callback_interval': 5.0,
        }
    
    def register_tab(self, tab_id: str, tab_panel):
        """Register a tab panel"""
        with self.lock:
            self.tab_panels[tab_id] = tab_panel
            print(f"✅ Registered {tab_id} with priority manager")
    
    def set_active_tab(self, tab_id: str):
        """Set active tab and adjust all priorities"""
        with self.lock:
            if self.active_tab == tab_id:
                return
            
            print(f"🔄 Switching priority: {self.active_tab} → {tab_id}")
            
            if self.active_tab and self.active_tab in self.tab_panels:
                self._set_priority(self.active_tab, self.LOW_PRIORITY)
                print(f"   ⬇️ {self.active_tab}: LOW priority")
            
            if tab_id in self.tab_panels:
                self._set_priority(tab_id, self.HIGH_PRIORITY)
                print(f"   ⬆️ {tab_id}: HIGH priority")
            
            self.active_tab = tab_id
    
    def _set_priority(self, tab_id: str, priority_config: dict):
        """Apply priority configuration to tab"""
        try:
            panel = self.tab_panels.get(tab_id)
            if not panel:
                return
            
            if hasattr(panel, 'alcon_system') and hasattr(panel.alcon_system, 'data_pipeline'):
                pipeline = panel.alcon_system.data_pipeline
                pipeline.config.iteration_delay = priority_config['iteration_delay']
                pipeline._callback_interval = priority_config['callback_interval']
                pipeline._gui_update_enabled = priority_config['gui_update']
                pipeline._graph_draw_enabled = priority_config['graph_draw']
            
            panel._gui_update_enabled = priority_config['gui_update']
            panel._graph_draw_enabled = priority_config['graph_draw']
            
        except Exception as e:
            print(f"❌ Set priority error for {tab_id}: {e}")
    
    def get_active_tab(self) -> str:
        """Get currently active tab"""
        with self.lock:
            return self.active_tab