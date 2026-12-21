$fn=90;

// ANCHO DEL SOPORTE
PLAl=130;

// MEDIDAS DE LA PLACA
PCBl=83.5;       // distancia entre agujeros a lo largo
PCBa=86;        // distancia entre agujeros a lo ancho
PCBdl=14;       // offset largo
PCBda=-40;      // offset ancho

rotate([180,0,0]){
difference(){
    union(){
        cube([125,100,3]);
        translate([3,10,-5]) cube([119,3,5]);
        translate([3,87,-5]) cube([119,3,5]);
        translate([3,10,-5]) cube([3,80,5]);
        translate([119,10,-5]) cube([3,80,5]);
        translate([3,15,-PLAl]) cube([119,3,PLAl]);
        translate([PCBdl,18,PCBda]) pota();
        translate([PCBdl+PCBl,18,PCBda]) pota();
        translate([PCBdl,18,PCBda-PCBa]) pota();
        translate([PCBdl+PCBl,18,PCBda-PCBa]) pota();
    }
    union(){
        translate([0,24,0]) linia();
        translate([0,59,0]) linia();
        //Tornillos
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
    translate([12,13.5,-1]) cylinder(r=4, h=5);
    translate([27,13.5,-1]) cylinder(r=4, h=5);
    translate([35,0,-1]) cube([45,27.5,5]);   
    translate([94,8,-1]) cylinder(r=4, h=5);
    translate([109,8,-1]) cylinder(r=4, h=5);
    translate([90,16,-1]) cube([23,10.8,5]);
    translate([88.2,21.4,-1]) cylinder(r=1, h=5);
    translate([114.8,21.4,-1]) cylinder(r=1, h=5);
}

module pota(){
    difference(){
        union(){
            cube([7,7,7]);
            intersection(){
                translate([0,-7,7]) rotate([-45,0,0]) cube([7,10,10]);
                cube([20,20,20]);
            }
        }
        union(){
            translate([3.5,-1,3.5]) rotate([-90,0,0]) cylinder(r=1, h=20);
        }
    }
}