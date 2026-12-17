from multiprocessing import Queue

from nodes.node import Node
from utils.config_utils import Struct
from utils.print_utils import print_locked as print
from utils.menu import Mode

# Rename the class to fit the node's name and add the class name to the node config.
class MovementNode(Node):
    def __init__(self, 
                 name:str, 
                 main_config:Struct,
                 node_config:Struct, 
                 own_queue:Queue,
                 sys_queue:Queue, 
                 send_queues:dict,
                 topic_configs:dict):

        super().__init__(name=name,
                         main_config=main_config,
                         node_config=node_config, 
                         sys_queue=sys_queue, 
                         own_queue=own_queue, 
                         send_queues=send_queues,
                         topic_configs=topic_configs)

    self.queues={
        "s-curve":[(40, 30, 1.5),(40, -30, 1.5), (0, 0, 0)],
        "drehung_360": [(0, -40, 4.0),(0, 0, 0),],
        "kreis_ccw": [(40, 25, 6.0),(0, 0, 0),],
        "quadrat_50cm": [(50, 0, 2.0),(0, 40, 1.0),(50, 0, 2.0),  
                        (0, 40, 1.0),(50, 0, 2.0),(0, 40, 1.0),   
                        (50, 0, 2.0),(0, 40, 1.0),(0, 0, 0),],
        "punkt_vorne_links_v2": [(50, 0, 2*5),(0, 40, 2),(50, 0, 2*5),(0, 0, 0),],
        "punkt_hinten_links": [(-50, 0, 2*5),(0, 40, 3),(50, 0, 5),    
                                (0, 0, 0),],
    }

    def select_queue(self, name: str):
        self.active_queue = self.queues[name]
        self.current_index = 0
        self.command_start_time = time.time()
    
    
    #self.active_queue = self.queues["quadrat"]  
    #self.current_index = 0
    #self.command_start_time = time.time()

    

    # ------
    # Any init-functionality beyond the base node goes here
    # ------

    # =====================================
    #     RUN STEP
    # =====================================
    def run_step(self):
        """
        This function is called once per run-loop interval.
        Any logic the node should execute once durcing every loop iteration goes here.
        """
        if self.current_index >= len(self.active_queue):
            return  # fertig, nichts mehr zu tun

        speed, turn, duration = self.active_queue[self.current_index]

        # Befehl an robot_controller schicken
        self.send_to_queues(recipients="robot_controller", msg=("set_auto_move", (speed, turn)))

        # Prüfen, ob Zeit für diesen Befehl abgelaufen ist
        if time.time() - self.command_start_time >= duration:
            self.current_index += 1
            self.command_start_time = time.time()
        pass
    # =====================================
    #     NODE FUNCTIONS
    # =====================================
    # Add any methods you want the node to be able to perform here.
    # Check the documentation to see which methods 
    # are already implemented in the base Node class.
