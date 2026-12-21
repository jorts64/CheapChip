$fn=90;

rotate([180,0,0]){
difference(){
    union(){
        cube([125,100,3]);
        translate([3,10,-5]) cube([119,3,5]);
        translate([3,87,-5]) cube([119,3,5]);
        translate([3,10,-5]) cube([3,80,5]);
        translate([119,10,-5]) cube([3,80,5]);
    }
    union(){
    translate([7,14,0]) linia();    
    translate([7,37.5,0]) linia();    
    translate([7,63,0]) linia();    
    translate([5,5,-1]) cylinder(r=1.5, h=5);
    translate([120,5,-1]) cylinder(r=1.5, h=5);
    translate([62.5,5,-1]) cylinder(r=1.5, h=5);
    translate([5,95,-1]) cylinder(r=1.5, h=5);
    translate([120,95,-1]) cylinder(r=1.5, h=5);
    translate([62.5,95,-1]) cylinder(r=1.5, h=5);
    }
}
}

module linia(){
    translate([4.8,6.1,-1]) cube([23,10.8,5]);
    translate([3,11.5,-1]) cylinder(r=1, h=5);
    translate([29.6,11.5,-1]) cylinder(r=1, h=5);
    translate([40,11.5,-1]) cylinder(r=4, h=5);
    translate([55,11.5,-1]) cylinder(r=4, h=5);
    translate([72,4.5,-1]) cube([31,14,5]);   
    translate([64.5,2.5,-1]) cylinder(r=1, h=5);
    translate([64.5,20.5,-1]) cylinder(r=1, h=5);
    translate([105.5,2.5,-1]) cylinder(r=1, h=5);
    translate([105.5,20.5,-1]) cylinder(r=1, h=5);
}