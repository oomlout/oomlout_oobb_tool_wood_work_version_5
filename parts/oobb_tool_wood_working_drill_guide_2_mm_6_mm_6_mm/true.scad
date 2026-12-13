$fn = 128;

difference() {
	union() {
		cylinder(h = 10, r = 10.0);
		translate(v = [0, 0, 9.9]) {
			cylinder(h = 5.6, r = 3.0);
		}
		translate(v = [0, 0, 15.5]) {
			cylinder(h = 0.5, r1 = 3.0, r2 = 2.5);
		}
	}
	union() {
		translate(v = [5.5, 0, 5.0]) {
			rotate(a = [90, 0, -90]) {
				difference() {
					union();
					union();
				}
			}
		}
		translate(v = [5.5, 0, 5.0]) {
			rotate(a = [90, 0, -90]) {
				difference() {
					union() {
						translate(v = [0, -2.7483316189099156, -1.25]) {
							cube(size = [10.1, 5.496663237819831, 2.5]);
						}
						translate(v = [0, 0, -1.25]) {
							linear_extrude(height = 2.5) {
								polygon(points = [[3.1734999999999998, 0.0], [1.5867500000000003, 2.7483316189099156], [-1.5867499999999992, 2.748331618909916], [-3.1734999999999998, 3.886416617094125e-16], [-1.5867500000000012, -2.748331618909915], [1.5867499999999977, -2.748331618909917]]);
							}
						}
					}
					union();
				}
			}
		}
		translate(v = [0, 0, 5.0]) {
			rotate(a = [0, 90, 0]) {
				cylinder(h = 10.1, r = 1.5);
			}
		}
		translate(v = [0, 0, -0.1]) {
			cylinder(h = 16.2, r = 1.0);
		}
	}
}
