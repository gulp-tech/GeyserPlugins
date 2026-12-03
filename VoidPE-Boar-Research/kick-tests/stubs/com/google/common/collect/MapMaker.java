// Test-only stub: permits Boar's unused chunk-cache constructor to initialize without Guava.
// Never included in the plugin JAR; it does not implement weak references.
package com.google.common.collect;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ConcurrentMap;
public final class MapMaker {
    public MapMaker weakValues() { return this; }
    public <K,V> ConcurrentMap<K,V> makeMap() { return new ConcurrentHashMap<>(); }
}
