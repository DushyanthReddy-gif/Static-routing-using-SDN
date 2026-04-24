# Static Routing using SDN Controller

## Overview
This project demonstrates static routing using an SDN controller (POX) with Mininet. Flow rules are manually installed to ensure packets follow a fixed path.

## Objective
- Implement static routing using SDN
- Define routing paths manually
- Verify packet delivery and behavior

## Tools Used
- Mininet
- POX Controller
- OpenFlow
- Ubuntu VM

## Topology
h1 → s1 → s2 → s3 → h2

## How It Works
1. Topology is created using Mininet  
2. Switches connect to the controller  
3. Controller installs static flow rules  
4. Packets follow a fixed path  

## Flow Rules
- Match: in_port, dl_type  
- Action: output port  

Example:
in_port=1 → output=2  
in_port=2 → output=1  

## Execution

### Start Controller
cd ~/pox  
python3.8 pox.py log.level --INFO static_routing  

### Run Topology
cd ~/sdn-static-routing  
sudo python3 topo.py  

## Testing

### Connectivity
pingall  

### Path Verification
h1 traceroute h2  

### Flow Rules
sudo ovs-ofctl dump-flows s1  
sudo ovs-ofctl dump-flows s2  
sudo ovs-ofctl dump-flows s3  

## Observations
- Fixed routing path observed  
- No dynamic routing  
- 0% packet loss  
- Consistent behavior after restart  

## Conclusion
This project demonstrates centralized routing control using SDN with predictable and consistent packet forwarding.
