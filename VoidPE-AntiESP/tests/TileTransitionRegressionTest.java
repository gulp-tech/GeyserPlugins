/* Real upstream block-view/transition classes with synthetic geometry; not a live packet test. */
import java.util.*;
import games.cubi.locatables.api.BlockSpatial;
import games.cubi.locatables.implementations.ImmutableBlockSpatialImpl;
import games.cubi.locatables.implementations.ImmutableLocatableImpl;
import games.cubi.raycastedantiesp.core.chunks.BlockInfoResolver;
import games.cubi.raycastedantiesp.core.tracked.NettyTileEntity;
import games.cubi.raycastedantiesp.core.utils.Clearable;
import games.cubi.raycastedantiesp.core.view.AbstractBlockView;
import games.cubi.raycastedantiesp.core.view.BlockView;
import games.cubi.raycastedantiesp.core.view.BlockViewTransition;
import ru.voidpe.antiesp.TileVisibilityRaycast;

public final class TileTransitionRegressionTest {
    static final class Extra implements Clearable { public void clear() {} }
    static final class Tile extends NettyTileEntity<Extra> {
        Tile(BlockSpatial pos,char id,boolean visible){super(pos,visible,NEVER_CHECKED,id);}
    }
    static final class RealView extends AbstractBlockView<Extra,Tile> {
        RealView(){super(new BlockInfoResolver(){
            public boolean isOccluding(int id){return id==1;}
            public boolean isTileEntity(int id){return id==2;}
            public boolean hasBlockEntityData(int id){return id==2;}
        },false,()->2);}
        protected Tile createTrackedTileEntity(BlockSpatial p,char id,boolean visible){return new Tile(p,id,visible);}
    }
    static void check(boolean v,String message){if(!v)throw new AssertionError(message);}
    public static void main(String[] a){
        UUID world=UUID.randomUUID(); RealView real=new RealView();
        var eye=new ImmutableLocatableImpl(world,0.5,65.62,0.5);
        var pos=new ImmutableBlockSpatialImpl(10,64,0);
        real.applyTileEntityCheckMode(true,0,t->{throw new AssertionError("unexpected repair");});
        var tile=real.updateOrInsertTileEntity(world,pos,(char)2,false);
        check(tile!=null && !tile.visible() && !tile.clientVisible(),"initial hidden state");
        BlockView floor=RaycastRegressionTest.view((x,y,z)->y==64 && x>=1 && x<=9 && z==0);
        BlockView wall=RaycastRegressionTest.view((x,y,z)->x==5 && y>=64 && y<=66 && z==0);
        long token=real.tileEntityCheckModeToken();
        byte yes=BlockView.VisibilityResolver.SHOW, no=BlockView.VisibilityResolver.HIDE;
        check(real.updateVisibilityForEachNeedingRecheck(5,1,token,2,t -> TileVisibilityRaycast.visible(0,4,16384,false,0,floor,eye,t,null)?yes:no)==1,"first check");
        check(tile.visible(),"exposed tile should become desired visible");
        real.flushPendingTransitions();List<BlockViewTransition.Type> seen=new ArrayList<>();
        real.drainTransitions((type,t,mode,epoch)->{check(t==tile && mode==token && epoch==2,"transition context");seen.add(type);});
        check(seen.equals(List.of(BlockViewTransition.Type.SHOW)),"expected SHOW transition "+seen);
        tile.setClientVisible(true);seen.clear();
        check(real.updateVisibilityForEachNeedingRecheck(5,7,token,2,t -> TileVisibilityRaycast.visible(0,4,16384,false,0,wall,eye,t,null)?yes:no)==1,"recheck");
        check(!tile.visible(),"walled tile should be hidden");real.flushPendingTransitions();
        real.drainTransitions((type,t,mode,epoch)->seen.add(type));
        check(seen.equals(List.of(BlockViewTransition.Type.HIDE)),"expected HIDE transition "+seen);
        System.out.println("PASS: real block-view SHOW for exposed floor chest and HIDE behind wall");
    }
}
