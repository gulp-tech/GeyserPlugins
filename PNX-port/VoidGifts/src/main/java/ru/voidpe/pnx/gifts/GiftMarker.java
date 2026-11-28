package ru.voidpe.pnx.gifts;

import org.powernukkitx.nbt.tag.CompoundTag;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.HexFormat;
import java.util.Optional;
import java.util.UUID;

/** Authenticates marker data; does not prevent copying a valid item or marker. */
final class GiftMarker {
    private static final String TYPE="voidpe_gift_type", NONCE="voidpe_gift_nonce", SIGNATURE="voidpe_gift_signature";
    private final byte[] key;
    private GiftMarker(byte[] key) { this.key=key.clone(); }
    static GiftMarker open(Path file, boolean allowCreation) throws IOException {
        Path path=file.toAbsolutePath().normalize(); Files.createDirectories(path.getParent());
        if(Files.isSymbolicLink(path)) throw new IOException("Gift secret must not be a symlink");
        if(!Files.exists(path,LinkOption.NOFOLLOW_LINKS)) {
            if(!allowCreation) throw new IOException("Gift secret is missing; refusing to replace it");
            byte[] created=new byte[32]; new SecureRandom().nextBytes(created);
            var flags=java.util.Set.of(StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE);
            FileChannel channel;
            try { channel=FileChannel.open(path,flags,java.nio.file.attribute.PosixFilePermissions.asFileAttribute(
                    java.nio.file.attribute.PosixFilePermissions.fromString("rw-------"))); }
            catch(UnsupportedOperationException e) { channel=FileChannel.open(path,flags); }
            try (FileChannel out=channel) {
                ByteBuffer buf=ByteBuffer.wrap(created); while(buf.hasRemaining()) out.write(buf); out.force(true);
            }
        }
        if(!Files.isRegularFile(path,LinkOption.NOFOLLOW_LINKS) || Files.size(path)!=32) throw new IOException("Gift secret is invalid; refusing to replace it");
        return new GiftMarker(Files.readAllBytes(path));
    }
    CompoundTag make(String type) {
        requireType(type); String nonce=UUID.randomUUID().toString();
        return new CompoundTag().putString(TYPE,type).putString(NONCE,nonce).putString(SIGNATURE,sign(type,nonce));
    }
    Optional<String> verify(CompoundTag data) {
        if(data==null) return Optional.empty();
        try {
            String type=data.getString(TYPE), nonce=data.getString(NONCE), signature=data.getString(SIGNATURE);
            requireType(type);
            if(!UUID.fromString(nonce).toString().equals(nonce)) return Optional.empty();
            byte[] actual=HexFormat.of().parseHex(signature);
            byte[] expected=HexFormat.of().parseHex(sign(type,nonce));
            return MessageDigest.isEqual(actual,expected) ? Optional.of(type) : Optional.empty();
        } catch(RuntimeException e) { return Optional.empty(); }
    }
    private String sign(String type,String nonce) {
        try {
            Mac mac=Mac.getInstance("HmacSHA256"); mac.init(new SecretKeySpec(key,"HmacSHA256"));
            return HexFormat.of().formatHex(mac.doFinal(("VoidGifts-v1\0"+type+"\0"+nonce).getBytes(StandardCharsets.UTF_8)));
        } catch(java.security.GeneralSecurityException e) { throw new IllegalStateException(e); }
    }
    static void requireType(String type) {
        if(type==null || !type.matches("[A-Za-z0-9_-]{1,64}")) throw new IllegalArgumentException("Invalid gift type");
    }
}
