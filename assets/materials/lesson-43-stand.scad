// mm; conceptual phone stand
phone_width = 74;
phone_thickness = 10;
width = phone_width + 6;
base_depth = 75;
base_t = 6;
angle = 65;
back_len = 75;
back_t = 5;
lip_h = 12;
union(){
  cube([width,base_depth,base_t]);
  translate([0,25,base_t]) rotate([angle,0,0]) cube([width,back_len,back_t]);
  translate([0,25-phone_thickness-7,base_t]) cube([width,4,lip_h]);
}