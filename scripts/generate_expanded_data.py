"""Regenerate reproducible, fully synthetic FreshWise CSVs (seed 6742026)."""
from pathlib import Path
import csv,random
from datetime import date,timedelta
target=Path(__file__).resolve().parents[1]
random.seed(6742026)
products=[
('Fresh Strawberry 250g','Produce',6,25,0.30,0.50,1.4,1.8),('Fresh Salad Box','Prepared Foods',5.5,40,.25,.60,1.35,1.7),('Yogurt 4-pack','Dairy',7,20,.35,.40,1.3,1.65),
('Blueberries 170g','Produce',5.99,18,.28,.55,1.34,1.74),('Raspberries 170g','Produce',6.99,16,.32,.65,1.38,1.85),('Organic Baby Spinach 142g','Produce',4.99,21,.27,.55,1.41,1.86),('Spring Mix 142g','Produce',5.49,24,.28,.62,1.40,1.80),('Avocado 2-pack','Produce',4.79,28,.24,.42,1.28,1.57),('Fresh Mango 2-pack','Produce',5.89,18,.26,.50,1.34,1.70),('Cut Pineapple 300g','Prepared Foods',6.49,14,.34,.72,1.46,1.95),
('Greek Yogurt 500g','Dairy',5.69,26,.30,.38,1.24,1.55),('Milk 1L','Dairy',4.59,35,.20,.28,1.20,1.45),('Fresh Mozzarella 225g','Dairy',7.49,14,.30,.44,1.26,1.56),('Cottage Cheese 450g','Dairy',5.29,14,.29,.36,1.27,1.62),('Hummus 250g','Deli',5.79,20,.29,.42,1.36,1.72),('Guacamole 200g','Deli',6.49,19,.31,.56,1.40,1.84),('Turkey Slices 200g','Deli',7.99,13,.35,.56,1.31,1.69),('Chicken Salad 250g','Prepared Foods',8.49,14,.42,.75,1.45,1.90),('Sushi Combo 8pc','Prepared Foods',11.99,12,.55,1.10,1.50,1.96),('Ready Meal Pasta 350g','Prepared Foods',9.49,11,.45,.85,1.41,1.92),
('Fresh Croissant 2pc','Bakery',4.99,30,.22,.43,1.35,1.75),('Sourdough Loaf 600g','Bakery',6.49,20,.27,.52,1.30,1.71),('Whole Wheat Bread 500g','Bakery',4.89,25,.21,.46,1.28,1.66),('Blueberry Muffin 2pc','Bakery',5.29,22,.24,.49,1.42,1.83),('Bagels 4-pack','Bakery',5.99,18,.26,.44,1.27,1.67),('Fresh Salmon 250g','Seafood',12.99,12,.50,1.15,1.34,1.76),('Cod Fillet 250g','Seafood',11.49,11,.48,1.00,1.33,1.74),('Chicken Breast 500g','Meat',10.49,20,.44,.85,1.30,1.70),('Ground Turkey 500g','Meat',9.49,17,.40,.78,1.34,1.76),('Beef Stir Fry 400g','Meat',13.49,12,.55,1.12,1.32,1.73),
]
headers=['lot_id','product','quantity','days_remaining','regular_price','variable_handling_cost','disposal_cost','baseline_daily_demand','record_date','store_id','category','supplier_id','temperature_check','snapshot_source']
stores=[f'STORE-{i:03d}' for i in range(1,21)]
legacy=[('STRAW-001',products[0],100,2,25),('SALAD-002',products[1],80,1,40),('YOG-003',products[2],120,3,20)]
rows=[]
for lid,p,qty,days,daily in legacy:
  name,cat,price,_,handling,disposal,_,_=p
  rows.append([lid,name,qty,days,f'{price:.2f}',f'{handling:.2f}',f'{disposal:.2f}',daily,'2026-11-01','STORE-001',cat,'SUP-001','PASS','SYNTHETIC_POS_WMS'])
for i,s in enumerate(stores):
  for j,p in enumerate(products):
    name,cat,price,daily,handling,disposal,l20,l40=p
    q=random.randint(24,180)
    life=random.choices([0,1,2,3,4,5],[.07,.26,.34,.23,.08,.02])[0]
    scale=random.uniform(.55,1.6)
    demand=max(3,round(daily*scale,1))
    age=random.choice([0,0,0,1,1,2])
    from datetime import date,timedelta
    snapshot=(date(2026,11,1)-timedelta(days=age)).isoformat()
    # A small set of fridge/temperature violations demonstrate a recorded check without conflating it with a food safety certificate.
    temp='HOLD' if random.random()<.025 else 'PASS'
    rows.append([f'FW-{i+1:03d}-{j+1:03d}',name,q,life,f'{price:.2f}',f'{handling:.2f}',f'{disposal:.2f}',demand,snapshot,s,cat,f'SUP-{j%12+1:03d}',temp,'SYNTHETIC_POS_WMS'])
with (target/'data/inventory.csv').open('w',newline='',encoding='utf-8') as f:
 w=csv.writer(f);w.writerow(headers);w.writerows(rows)
with (target/'data/demand_response.csv').open('w',newline='',encoding='utf-8') as f:
 w=csv.writer(f);w.writerow(['product','discount_rate','demand_lift']);
 for p in products:
  name,cat,price,daily,handling,disposal,l20,l40=p
  for d,lift in [(0,1),(.2,l20),(.4,l40)]: w.writerow([name,f'{d:.2f}',f'{lift:.2f}'])

print(f"Wrote {len(rows)} inventory rows and {len(products)*3} demand-response rows to {target / 'data'}")
