package net.luckperms.api.model.user;
import net.luckperms.api.cacheddata.CachedDataManager;
public interface User {String getPrimaryGroup();default CachedDataManager getCachedData(){return null;}}
