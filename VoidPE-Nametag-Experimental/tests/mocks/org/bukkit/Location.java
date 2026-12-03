package org.bukkit;
public class Location {public final World world; public final double x,y,z; public Location(World w,double x,double y,double z){world=w;this.x=x;this.y=y;this.z=z;} public World getWorld(){return world;}public double distanceSquared(Location b){if(!world.equals(b.world))throw new IllegalArgumentException(); return Math.pow(x-b.x,2)+Math.pow(y-b.y,2)+Math.pow(z-b.z,2);}}
