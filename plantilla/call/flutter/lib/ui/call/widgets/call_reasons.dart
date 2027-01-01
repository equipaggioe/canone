import 'package:flutter/widgets.dart';

import '../../../data/services/api/api.dart';
import '../../../l10n/app_localizations.dart';
import '../video_call_controller.dart';
import 'call_photo.dart';

/// What the screen of a call says for a reason to call.
typedef CallReasonText = ({
  String title,

  /// What the person has to know before it calls.
  String about,

  /// When somebody attends, for whoever finds nobody.
  String hours,
});

// flutter.md, «Videollamada»: each repository completes it, as calling.py in the server. A reason
// that it adds does not compile without its own.
CallReasonText callReasonText(AppLocalizations l, CallReason reason) => switch (reason) {
  CallReason.verification => (
    title: l.callVerificationTitle,
    about: l.callVerificationAbout,
    hours: l.callVerificationHours,
  ),
};

/// What takes the photo that the operator asks for, or null if the calls of [reason] ask for none.
Widget? callPhoto(
  CallReason reason, {
  required VideoCallController call,
  required String callId,
  required String photo,
  required VoidCallback onSent,
}) => switch (reason) {
  CallReason.verification => CallPhoto(
    key: ValueKey(photo),
    call: call,
    callId: callId,
    photo: photo,
    onSent: onSent,
  ),
};
