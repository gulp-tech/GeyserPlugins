/* Real upstream BlockView and tile state, not a real packet or server test. */
import java.util.UUID;
import games.cubi.locatables.implementations.ImmutableBlockSpatialImpl;
import games.cubi.locatables.implementations.ImmutableLocatableImpl;
import games.cubi.raycastedantiesp.core.tracked.TrackedTileEntity;
import ru.voidpe.antiesp.NearbyTileUpdate;
public final class RealViewUpdateTest {
    static void check(boolean b, String m) { if (!b) throw new AssertionError(m); }
    public static void main(String[] args) {
        UUID world=UUID.randomUUID();
        var view=new TileTransitionRegressionTest.RealView();
        var location=new ImmutableBlockSpatialImpl(1,64,0);
        var eye=new ImmutableLocatableImpl(world,0,64,0);
        view.applyTileEntityCheckMode(true,0,t->{});
        var tracked=view.updateOrInsertTileEntity(world,location,(char)2,false);
        check(!tracked.visible() && !tracked.clientVisible(),"starts hidden");
        check(view.updateOrInsertTileEntity(world,location,(char)2,true)==tracked,"reuses same tracked state");
        check(!tracked.visible(),"v3 ignores visibleIfNew for existing tracked state");
        check(NearbyTileUpdate.allow(tracked,view,location,eye,world)==tracked,"same state");
        check(tracked.visible() && tracked.clientVisible(),"near update restores desired and outbound visibility");
        check(tracked.lastChecked()==TrackedTileEntity.NEVER_CHECKED,"recheck reset");
        System.out.println("PASS real BlockView: stale hidden state reused and reset for nearby update");
    }
}
