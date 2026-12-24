## Sim-To-Real micro-python Library

Inspired from : [SimToReal](https://github.com/NidharVignesh/sim2real-framework) by [NidharshanV](https://github.com/NidharVignesh)

* What is inside this repository: 

    All the hardware configs and the simulation for PPO traning and the basic implementation of the Libray. 

The microsim2real library compatible with micro-python will be developed in this separate repository. [Link](https://github.com/nilum2002/microsim2real)



## Robot Hardware :
<p align="center">
    <img src="./data/figures/robot.jpg" alt="Robot hardware" width="50%">
</p>

The whole project based on the open source [SelfRisingRobot](https://github.com/homemadegarbage/SelfRisingRobot). Robot design credit goes to original owners.


Components you need :

| Component  | Link  | Price |
|---|---|---|
|  Seeds studio esp32-c3 |  [URL](https://wiki.seeedstudio.com/XIAO_ESP32C3_Getting_Started/) |   USD 4.90|
| MPU6050  | [URL](https://www.aliexpress.com/item/1005007989748804.html)   |USD 0.18   |
|  Battery |  [URL](https://www.aliexpress.com/item/1005013074403891.html) | USD 4.70  |

Design files are here : [click-here](sim/3Dmodel)


## Working demo available here : 

<p align="center">

[![Watch the video](https://img.youtube.com/vi/RiIamGNj7PE/hqdefault.jpg)](https://www.youtube.com/shorts/RiIamGNj7PE)

</p>


## How this robot works :

The robot is trained in simulation and taught how to stand up itself. We used [MuJoCo](https://mujoco.org/) + [PPO](https://stable-baselines3.readthedocs.io/en/master/modules/ppo.html) into working code deployable on real hardware (ESP32). 

<p align="center">
    <img src="./data/figures/sim.png" alt="Simulation view" width="50%">
</p>


Detailed view is here : [Link](sim/RL/README.md)

Library implementation is available here : [Link](https://github.com/nilum2002/microsim2real)



## Setup Guide


Open Thony IDE and flash the esp32. 

Clone the repository and build the library. 

```
git clone "https://github.com/nilum2002/Sim-To-Real"

cd Sim-To-Real

uv init 

uv sync

cd microsim2real-lib

uv run pip uv pip install -e .
```

Upload library to esp32.

```
# check the connected list in usb 
    
mpremote connect list
```

```
uv run mpremote mip install ./package.json
``` 

In Thony IDE also Upload your policy in .mpy format. 

Then use [main.py](main.py). 


Happy debugging and More exciting updates later !


## Contributors

<p>
  <a href="https://github.com/nilum2002" style="margin-right: 12px;"><img src="https://github.com/nilum2002.png" width="100" height="100" alt="nilum2002's GitHub profile" style="border-radius: 50%; object-fit: cover;"></a>
  <a href="https://github.com/yasanthaniroshan" style="margin-right: 12px;"><img src="https://github.com/yasanthaniroshan.png" width="100" height="100" alt="yasanthaniroshan's GitHub profile" style="border-radius: 50%; object-fit: cover;"></a>
   <a href="https://github.com/NidharVignesh" style="margin-right: 12px;"><img src="https://github.com/NidharVignesh.png" width="100" height="100" alt="nilum2002's GitHub profile" style="border-radius: 50%; object-fit: cover;"></a>  
</p>
