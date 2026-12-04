/* Exercise the upstream JAR raycast with a synthetic block view; not a live Paper/Geyser test. */
import java.lang.reflect.Proxy;
import java.util.UUID;
import games.cubi.locatables.api.Spatial;
import games.cubi.locatables.implementations.ImmutableBlockSpatialImpl;
import games.cubi.locatables.implementations.ImmutableLocatableImpl;
import games.cubi.raycastedantiesp.core.chunks.ChunkOcclusionView;
import games.cubi.raycastedantiesp.core.raycast.RaycastUtil;
import games.cubi.raycastedantiesp.core.view.BlockView;
import ru.voidpe.antiesp.TileVisibilityRaycast;

public final class RaycastRegressionTest {
    interface Solid { boolean test(int x,int y,int z); }
    static BlockView view(Solid blocks) {
        return (BlockView) Proxy.newProxyInstance(BlockView.class.getClassLoader(), new Class<?>[]{BlockView.class}, (obj,m,a) -> {
            if (m.getName().equals("getChunkOcclusionView") && a.length == 3) {
                int cx=(Integer)a[0], cy=(Integer)a[1], cz=(Integer)a[2];
                return (ChunkOcclusionView)(x,y,z) -> blocks.test((cx<<4)+x,(cy<<4)+y,(cz<<4)+z);
            }
            throw new UnsupportedOperationException(m.toString());
        });
    }
    static boolean canSee(int allowance, int radius, BlockView view, ImmutableLocatableImpl eye, Spatial target,float yOffset) {
        return RaycastUtil.raycastUnrolledAccumulated(allowance,radius*radius,128*128,false,yOffset,view,eye,target,null);
    }
    static void expect(boolean got, boolean want, String name) {
        if(got != want) throw new AssertionError(name+": got "+got+" expected "+want);
        System.out.println("PASS "+name+": "+got);
    }
    public static void main(String[] a) {
        UUID w=UUID.randomUUID();
        var eye = new ImmutableLocatableImpl(w,0.5,65.62,0.5);
        var player = new ImmutableLocatableImpl(w,10.5,64,0.5);
        var chest = new ImmutableBlockSpatialImpl(10,64,0);
        BlockView open=view((x,y,z)->false);
        BlockView wall=view((x,y,z)->x==5 && y>=64 && y<=66 && z==0);
        BlockView thick=view((x,y,z)->x>=3 && x<=6 && y>=64 && y<=66 && z==0);
        BlockView floor=view((x,y,z)->y==64 && x>=1 && x<=9 && z==0);
        expect(canSee(0,2,open,eye,player,1.5f),true,"player in open");
        expect(canSee(0,2,wall,eye,player,1.5f),false,"single-block wall strict");
        expect(canSee(3,8,wall,eye,player,1.5f),true,"single-block wall original allowance");
        expect(canSee(3,8,thick,eye,player,1.5f),false,"four-block wall original allowance");
        expect(canSee(0,2,floor,eye,chest,0f),false,"strict chest center ray intersects floor");
        expect(canSee(3,8,floor,eye,chest,0f),false,"original single center ray can still hide exposed chest");
        expect(canSee(0,2,floor,eye,chest,0.49f),true,"near-top fallback sees exposed chest");
        expect(canSee(0,2,thick,eye,chest,0.49f),false,"near-top fallback does not bypass full wall");
        expect(TileVisibilityRaycast.visible(0,4,128*128,false,0,open,eye,chest,null),true,"patched open chest");
        expect(TileVisibilityRaycast.visible(0,4,128*128,false,0,floor,eye,chest,null),true,"patched floor-level visible chest");
        expect(TileVisibilityRaycast.visible(0,4,128*128,false,0,wall,eye,chest,null),false,"patched chest behind wall remains hidden");
        expect(TileVisibilityRaycast.visible(0,4,128*128,false,0,thick,eye,chest,null),false,"patched chest behind thick wall remains hidden");
        expect(TileVisibilityRaycast.visible(0,4,4*4,false,0,open,eye,chest,null),false,"patched chest outside configured raycast radius");
        expect(TileVisibilityRaycast.visible(0,4,128*128,false,1.5f,wall,eye,player,null),false,"non-block targets retain original raycast");
    }
}
