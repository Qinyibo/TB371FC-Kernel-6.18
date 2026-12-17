#!/usr/bin/env python3
"""Stage a TB371FC rear S5K4H7 ID-only DTB using verified factory rails."""
import argparse
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

def cmd(*args):
    return subprocess.check_output(args, text=True).strip()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--sha256", required=True)
    a=p.parse_args()
    if hashlib.sha256(a.baseline.read_bytes()).hexdigest() != a.sha256.lower():
        p.error("unexpected baseline DTB")
    if a.output.exists() or a.output.suffix != ".dtb":
        p.error("output must be a new DTB")

    with tempfile.TemporaryDirectory() as q:
        f=Path(q)/"working.dtb"
        shutil.copyfile(a.baseline,f)
        rd=lambda n,k,t="s": cmd("fdtget","-t",t,str(f),n,k)
        prop=lambda n: cmd("fdtget","-p",str(f),n).splitlines()
        nodes=lambda n: cmd("fdtget","-l",str(f),n).splitlines()
        put=lambda n,k,t,*v: cmd("fdtput","-t",t,str(f),n,k,*[str(s) for s in v])
        create=lambda n: cmd("fdtput","-c",str(f),n)
        hx=lambda n,k: int(rd(n,k,"x"),16)
        soc="/soc@0"
        cci=soc+"/cci@ac4f000"
        cam=soc+"/camss@ac6a000"
        static_off=(cam,soc+"/cci@ac50000")
        camcc=soc+"/clock-controller@ad00000"
        pin=soc+"/pinctrl@f100000"
        rsc=soc+"/rsc@18200000"
        pa=rsc+"/regulators-0"
        pc=rsc+"/regulators-1"
        assert "lenovo,tb371fc" in rd("/","compatible").split()
        assert rd(camcc,"status") == "okay" and rd(cci,"status") == "okay"
        assert all(rd(n,"status")=="disabled" for n in static_off)
        assert rd(pa,"compatible")=="qcom,pm8150-rpmh-regulators" and rd(pa,"qcom,pmic-id")=="a"
        assert rd(pc,"compatible")=="qcom,pm8150l-rpmh-regulators" and rd(pc,"qcom,pmic-id")=="c"
        assert not ({"ldo3","ldo5"} & set(nodes(pc))) and "ldo13" not in nodes(pa)
        assert hx(pc,"vdd-l4-l5-l6-supply")==hx(pc+"/bob","phandle")
        assert hx(pa,"vdd-l13-l16-l17-supply")==hx(pc+"/bob","phandle")
        assert "vdd-l2-l3-supply" not in prop(pc)
        reserved=[int(v,16) for v in rd(pin,"gpio-reserved-ranges","x").split()]
        assert len(reserved)%2==0
        assert not any(n<=g<n+w for n,w in zip(reserved[::2],reserved[1::2]) for g in (93,94))

        old=cmd("dtc","-q","-I","dtb","-O","dts",str(f))
        vals=[int(x,16) for x in re.findall(r"^\s*(?:linux,)?phandle = <(0x[0-9a-f]+)>;",old,re.M)]
        nextid=max(vals)+1
        assert nextid+6<0xffffffff
        def handle(node):
            nonlocal nextid
            cur=nextid
            nextid+=1
            put(node,"phandle","x",f"{cur:x}")
            return f"{cur:x}"
        def rail(parent,name,label,uv):
            n=parent+"/"+name
            create(n)
            put(n,"regulator-name","s",label)
            put(n,"regulator-min-microvolt","u",uv)
            put(n,"regulator-max-microvolt","u",uv)
            return handle(n)
        put(pc,"vdd-l2-l3-supply","x",f'{hx(pc+"/smps8","phandle"):x}')
        vdda=rail(pa,"ldo13","tb371fc_cam_rear_avdd",2800000)
        vddd=rail(pc,"ldo3","tb371fc_cam_rear_dvdd",1200000)
        vddio=rail(pc,"ldo5","tb371fc_cam_vio",1800000)

        pinstate=pin+"/tb371fc-rear-id-state"
        create(pinstate)
        state=handle(pinstate)
        rst=pinstate+"/reset-pins"
        clk=pinstate+"/mclk-pins"
        for node, gpio, fn, ma, bias in ((rst,"gpio93","gpio",2,"bias-pull-down"),
                (clk,"gpio94","cam_mclk",16,"bias-disable")):
            create(node);put(node,"pins","s",gpio);put(node,"function","s",fn)
            put(node,"drive-strength","u",ma);put(node,bias,"s")

        bus=cci+"/i2c-bus@0"
        assert not nodes(bus)
        sensor=bus+"/camera@10"
        create(sensor)
        put(sensor,"compatible","s","samsung,s5k4h7")
        put(sensor,"reg","u",16)
        cc=f"{hx(camcc,'phandle'):x}"
        for key in ("clocks","assigned-clocks"):
            put(sensor,key,"x",cc,"49")  # CAM_CC_MCLK0_CLK (73)
        put(sensor,"assigned-clock-rates","u",24000000)
        put(sensor,"reset-gpios","x",f"{hx(pin,'phandle'):x}","5d","1")
        put(sensor,"pinctrl-names","s","default")
        put(sensor,"pinctrl-0","x",state)
        for key,v in (("vdda",vdda),("vddd",vddd),("vddio",vddio)):
            put(sensor,key+"-supply","x",v)
        create(sensor+"/port")
        rear=sensor+"/port/endpoint"
        phy=cam+"/ports/port@0/endpoint"
        create(rear);create(phy)
        rear_handle=handle(rear);phy_handle=handle(phy)
        put(rear,"clock-lanes","u",0)
        put(rear,"data-lanes","u",1,2,3,4)
        put(rear,"link-frequencies","x","0",f"{366000000:x}")
        put(rear,"remote-endpoint","x",phy_handle)
        put(phy,"clock-lanes","u",7)
        put(phy,"data-lanes","u",0,1,2,3)
        put(phy,"bus-type","u",4)
        put(phy,"remote-endpoint","x",rear_handle)
        assert all(rd(n,"status")=="disabled" for n in static_off)
        result=f.read_bytes()
    with a.output.open("xb") as fd:
        fd.write(result)
    print("OFFLINE_S5K4H7_ID_ONLY",hashlib.sha256(result).hexdigest())

if __name__=="__main__":
    main()
