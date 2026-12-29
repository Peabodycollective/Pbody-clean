import {generateMnemonic,validateMnemonic,mnemonicToSeedSync} from '@scure/bip39';
import {wordlist} from '@scure/bip39/wordlists/english';
import {HDKey} from '@scure/bip32';
import {bech32} from '@scure/base';
import {sha256} from '@noble/hashes/sha256';
import {ripemd160} from '@noble/hashes/ripemd160';
globalThis.__pbodyRebuildProbe = {generateMnemonic,validateMnemonic,mnemonicToSeedSync,wordlist,HDKey,bech32,sha256,ripemd160,crypto};
