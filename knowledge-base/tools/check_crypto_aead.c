/* Teaching-only AES-GCM API checks. Fixed key/nonce are NEVER production inputs. */
#include <assert.h>
#include <openssl/evp.h>
#include <stdio.h>
#include <string.h>

static const unsigned char key[32] = {1};
static const unsigned char nonce[12] = {2};

static int encrypt(const unsigned char *aad, int aadlen,
                   const unsigned char *plain, int plainlen,
                   unsigned char *cipher, unsigned char *tag) {
    EVP_CIPHER_CTX *ctx = EVP_CIPHER_CTX_new();
    int len = 0, total = 0, ok = 0;
    if (!ctx) return 0;
    if (!EVP_EncryptInit_ex(ctx, EVP_aes_256_gcm(), NULL, key, nonce)) goto done;
    if (!EVP_EncryptUpdate(ctx, NULL, &len, aad, aadlen)) goto done;
    if (!EVP_EncryptUpdate(ctx, cipher, &len, plain, plainlen)) goto done;
    total = len;
    if (!EVP_EncryptFinal_ex(ctx, cipher + total, &len)) goto done;
    total += len;
    if (!EVP_CIPHER_CTX_ctrl(ctx, EVP_CTRL_GCM_GET_TAG, 16, tag)) goto done;
    ok = total == plainlen;
done:
    EVP_CIPHER_CTX_free(ctx);
    return ok;
}

static int decrypt(const unsigned char *aad, int aadlen,
                   const unsigned char *cipher, int cipherlen,
                   const unsigned char *tag, unsigned char *plain) {
    EVP_CIPHER_CTX *ctx = EVP_CIPHER_CTX_new();
    int len = 0, total = 0, ok = 0;
    if (!ctx) return 0;
    if (!EVP_DecryptInit_ex(ctx, EVP_aes_256_gcm(), NULL, key, nonce)) goto done;
    if (!EVP_DecryptUpdate(ctx, NULL, &len, aad, aadlen)) goto done;
    if (!EVP_DecryptUpdate(ctx, plain, &len, cipher, cipherlen)) goto done;
    total = len;
    if (!EVP_CIPHER_CTX_ctrl(ctx, EVP_CTRL_GCM_SET_TAG, 16, (void *)tag)) goto done;
    if (EVP_DecryptFinal_ex(ctx, plain + total, &len) <= 0) goto done;
    ok = total + len == cipherlen;
done:
    if (!ok) memset(plain, 0, (size_t)cipherlen); /* never expose unauthenticated plaintext */
    EVP_CIPHER_CTX_free(ctx);
    return ok;
}

int main(void) {
    const unsigned char aad[] = "version=1;account=alice";
    const unsigned char wrong_aad[] = "version=1;account=bob";
    const unsigned char message[] = "private record";
    const int mlen = (int)sizeof message - 1;
    unsigned char cipher[sizeof message] = {0}, tag[16] = {0};
    unsigned char output[sizeof message] = {0}, altered[sizeof message] = {0};
    unsigned char bad_tag[16];
    assert(encrypt(aad, (int)sizeof aad - 1, message, mlen, cipher, tag));
    assert(decrypt(aad, (int)sizeof aad - 1, cipher, mlen, tag, output));
    assert(memcmp(output, message, (size_t)mlen) == 0);
    assert(!decrypt(wrong_aad, (int)sizeof wrong_aad - 1, cipher, mlen, tag, output));
    assert(output[0] == 0);
    memcpy(altered, cipher, (size_t)mlen);
    altered[0] ^= 1;
    assert(!decrypt(aad, (int)sizeof aad - 1, altered, mlen, tag, output));
    memcpy(bad_tag, tag, sizeof tag);
    bad_tag[0] ^= 1;
    assert(!decrypt(aad, (int)sizeof aad - 1, cipher, mlen, bad_tag, output));
    assert(decrypt(aad, (int)sizeof aad - 1, cipher, mlen, tag, output)); /* replay still verifies */
    puts("CRYPTO-AEAD: roundtrip, altered AAD/cipher/tag rejection and replay boundary passed");
    return 0;
}
