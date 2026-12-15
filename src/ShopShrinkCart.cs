using System;
using Photon.Pun;
using UnityEngine;
using Rules = BetterCarts.Core.ShopShrink;

namespace BetterCarts
{
    /// <summary>
    /// On the root of the LONG and BIG BOII (next to the cart's PhotonView): shrinks the cart in the shop's extraction zone
    /// so the extraction tube does not destroy it (<see cref="Rules"/>). Approach after Vippy's ScalerCore (MIT): scale the
    /// root, scale RoomVolumeCheck.currentSize/CheckPosition with it, apply the scale every LateUpdate.
    ///
    /// The host decides (its own OverlapBox with the cart's full-size room check, so shrinking cannot make the cart leave
    /// the zone) and sends the decision to the other players by RPC; every player animates the scale itself.
    /// </summary>
    internal sealed class ShopShrinkCart : MonoBehaviour
    {
        private const float CheckInterval = 0.25f;
        public const string RpcName = "BetterCartsShopShrinkRPC";

        private Vector3 _originalScale;
        private Vector3 _originalCheckSize;
        private Vector3 _originalCheckPosition;
        private RoomVolumeCheck _roomCheck;
        private PhotonView _view;
        private int _roomMask;
        private bool _shop;

        private bool _shrunk;
        private float _factor = 1f;
        private float _outside;
        private float _nextCheck;

        private void Start()
        {
            _shop = SemiFunc.RunIsShop();
            if (!_shop)
            {
                enabled = false;
                return;
            }
            _originalScale = transform.localScale;
            _roomCheck = GetComponent<RoomVolumeCheck>();
            if (_roomCheck != null)
            {
                _originalCheckSize = _roomCheck.currentSize;
                _originalCheckPosition = _roomCheck.CheckPosition;
            }
            _view = GetComponent<PhotonView>();
            _roomMask = LayerMask.GetMask("RoomVolume");
        }

        private void Update()
        {
            try
            {
                if (!SemiFunc.IsMasterClientOrSingleplayer() || Time.time < _nextCheck)
                    return;
                _nextCheck = Time.time + CheckInterval;
                bool want = Rules.WantShrunk(InExtractionZone(), _shrunk, CheckInterval, ref _outside);
                if (want == _shrunk)
                    return;
                SetShrunk(want);
                if (SemiFunc.IsMultiplayer() && _view != null)
                    _view.RPC(RpcName, RpcTarget.Others, want);
            }
            catch (Exception e)
            {
                Plugin.Log.LogError("[ShopShrink] " + e);
                enabled = false;
            }
        }

        [PunRPC]
        private void BetterCartsShopShrinkRPC(bool shrunk, PhotonMessageInfo info)
        {
            if (SemiFunc.MasterOnlyRPC(info))
                SetShrunk(shrunk);
        }

        private void SetShrunk(bool shrunk)
        {
            _shrunk = shrunk;
            Plugin.Log.LogInfo($"[ShopShrink] {name}: {(shrunk ? "shrinking" : "growing back")}");
        }

        private void LateUpdate()
        {
            if (!_shop || (!_shrunk && _factor >= 1f))
                return;
            _factor = Rules.Step(_factor, _shrunk, Time.deltaTime);
            transform.localScale = _originalScale * _factor;
            if (_roomCheck != null)
            {
                _roomCheck.currentSize = _originalCheckSize * _factor;
                _roomCheck.CheckPosition = _originalCheckPosition * _factor;
            }
        }

        /// <summary>Like RoomVolumeCheck.CheckSet, but always with the full-size box.</summary>
        private bool InExtractionZone()
        {
            Vector3 size = _originalCheckSize == Vector3.zero ? _originalScale : _originalCheckSize;
            Vector3 center = transform.position + transform.rotation * _originalCheckPosition;
            foreach (var collider in Physics.OverlapBox(center, size / 2f, transform.rotation, _roomMask))
            {
                var room = collider.GetComponentInParent<RoomVolume>();
                if (room != null && room.Extraction)
                    return true;
            }
            return false;
        }
    }
}
