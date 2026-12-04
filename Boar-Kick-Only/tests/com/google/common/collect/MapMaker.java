package com.google.common.collect;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ConcurrentMap;
/** Minimal test stub, not included in the extension. */
public class MapMaker {
 public MapMaker weakKeys(){return this;} public MapMaker weakValues(){return this;}
 public <K,V> ConcurrentMap<K,V> makeMap(){return new ConcurrentHashMap<>();}
}
