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
					union() {
						translate(v = [0, -2.9981799479017264, -1.5]) {
							cube(size = [10.1, 5.996359895803453, 3]);
						}
						translate(v = [0, 0, -1.5]) {
							linear_extrude(height = 3) {
								polygon(points = [[3.4619999999999997, 0.0], [1.7310000000000003, 2.9981799479017264], [-1.7309999999999992, 2.9981799479017264], [-3.4619999999999997, 4.2397272186481365e-16], [-1.7310000000000014, -2.998179947901726], [1.7309999999999977, -2.9981799479017277]]);
							}
						}
					}
					union();
				}
			}
		}
		translate(v = [5.5, 0, 5.0]) {
			rotate(a = [90, 0, -90]) {
				difference() {
					union();
					union();
				}
			}
		}
		translate(v = [0, 0, 5.0]) {
			rotate(a = [0, 90, 0]) {
				cylinder(h = 10.1, r = 1.8);
			}
		}
		translate(v = [0, 0, -0.1]) {
			cylinder(h = 16.2, r = 1.1);
		}
	}
}
