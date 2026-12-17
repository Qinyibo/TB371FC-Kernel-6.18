// SPDX-License-Identifier: GPL-2.0
/* TB371FC stock-verified HI1339 ID-only probe. Never writes sensor registers. */
#include <linux/clk.h>
#include <linux/delay.h>
#include <linux/gpio/consumer.h>
#include <linux/i2c.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/regulator/consumer.h>

static int hi1339_id_probe(struct i2c_client *c)
{
   struct device *dev = &c->dev;
   struct regulator *supplies[3];
   const char *names[] = { "vddio", "vdda", "vddd" };
   struct gpio_desc *reset;
   struct clk *xclk;
   u8 reg[2] = { 0x07, 0x16 }, data[2] = {};
   struct i2c_msg msg[2] = {
      {.addr=c->addr,.len=2,.buf=reg},
      {.addr=c->addr,.flags=I2C_M_RD,.len=2,.buf=data},
   };
   int i, started = 0, ret;
   u16 id;
   if (c->addr != 0x20 || !device_property_read_bool(dev, "lenovo,id-only"))
      return -ENODEV;
   for (i=0;i<3;i++) {
      supplies[i]=devm_regulator_get(dev,names[i]);
      if (IS_ERR(supplies[i]))
         return dev_err_probe(dev,PTR_ERR(supplies[i]),"regulator %s\n",names[i]);
   }
   xclk=devm_clk_get(dev,NULL);
   if (IS_ERR(xclk))
      return dev_err_probe(dev,PTR_ERR(xclk),"front clock\n");
   if (clk_get_rate(xclk)!=24000000)
      return dev_err_probe(dev,-EINVAL,"front clock not exactly 24 MHz\n");
   reset=devm_gpiod_get(dev,"reset",GPIOD_OUT_HIGH);
   if (IS_ERR(reset))
      return dev_err_probe(dev,PTR_ERR(reset),"front reset\n");
   usleep_range(1000,1500);
   for (i=0;i<3;i++) {
      ret=regulator_enable(supplies[i]);
      if (ret)
         goto out;
      started++;
      usleep_range(1000,1500);
   }
   ret=clk_prepare_enable(xclk);
   if (ret)
      goto out;
   usleep_range(1000,1500);
   gpiod_set_value_cansleep(reset,0);
   usleep_range(10000,12000);
   ret=i2c_transfer(c->adapter,msg,2);
   id=((u16)data[0]<<8)|data[1];
   dev_info(dev,"TB371FC_HI1339_ID addr=0x%02x reg=0x0716 transfer=%d raw=0x%04x\n",c->addr,ret,id);
   if (ret==2)
      ret=id==0x1339?0:-ENODEV;
   else if (ret>=0)
      ret=-EIO;
   gpiod_set_value_cansleep(reset,1);
   clk_disable_unprepare(xclk);
out:
   while(started)
      regulator_disable(supplies[--started]);
   return ret;
}

static const struct of_device_id hi1339_id_of[]={
   { .compatible="lenovo,tb371fc-hi1339-id" },{}
};
MODULE_DEVICE_TABLE(of,hi1339_id_of);
static struct i2c_driver hi1339_id_driver={
   .driver={.name="tb371fc-hi1339-id",.of_match_table=hi1339_id_of},
   .probe=hi1339_id_probe,
};
module_i2c_driver(hi1339_id_driver);
MODULE_LICENSE("GPL");
